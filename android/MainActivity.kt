package com.myollama.myollama_mobile

import android.os.Bundle
import android.os.FileObserver
import io.flutter.embedding.android.FlutterFragmentActivity
import org.json.JSONObject
import java.io.File
import java.net.InetAddress
import java.net.ServerSocket
import java.util.concurrent.Executors

class MainActivity : FlutterFragmentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        NativeEngine.attach(filesDir, applicationInfo.nativeLibraryDir)
    }

    override fun onDestroy() {
        if (isFinishing) NativeEngine.close()
        super.onDestroy()
    }
}

private object NativeEngine {
    private val worker = Executors.newSingleThreadExecutor()
    private var observer: FileObserver? = null
    private var process: Process? = null

    @Synchronized
    fun attach(files: File, nativeLibraries: String) {
        if (observer != null) return
        val data = File(files, "data")
        val exchange = File(data, "engine").apply { mkdirs() }
        @Suppress("DEPRECATION")
        val watcher = object : FileObserver(exchange.path, FileObserver.MOVED_TO) {
            override fun onEvent(event: Int, name: String?) {
                if (name == "request.json") {
                    worker.execute { launch(data, exchange, nativeLibraries) }
                }
            }
        }
        observer = watcher
        watcher.startWatching()
        if (File(exchange, "request.json").isFile) {
            worker.execute { launch(data, exchange, nativeLibraries) }
        }
    }

    @Synchronized
    fun close() {
        observer?.stopWatching()
        observer = null
        worker.execute {
            process?.destroyForcibly()
            process = null
        }
    }

    private fun launch(data: File, exchange: File, nativeLibraries: String) {
        val requestFile = File(exchange, "request.json")
        val request = try {
            JSONObject(requestFile.readText())
        } catch (_: Exception) {
            return
        }
        val id = request.optString("id")
        val key = request.optString("key")
        val name = request.optString("file")
        if (!id.matches(Regex("[a-f0-9]{32}"))) return
        val response = JSONObject().put("id", id)
        try {
            require(key.matches(Regex("[a-f0-9]{64}")))
            require(name.matches(Regex("[a-zA-Z0-9_.-]{1,160}\\.gguf")))
            val models = File(data, "models").canonicalFile
            val model = File(models, name).canonicalFile
            require(model.parentFile == models && model.isFile)
            process?.let {
                if (it.isAlive) it.destroyForcibly().waitFor()
            }
            val address = InetAddress.getByName("127.0.0.1")
            val port = ServerSocket(0, 1, address).use { it.localPort }
            val executable = File(nativeLibraries, "libmyollama_server.so")
            val keyFile = File(exchange, "key").apply { writeText(key + "\n") }
            val command = listOf(
                executable.absolutePath, "-m", model.absolutePath,
                "--alias", "local", "--host", "127.0.0.1", "--port", "$port",
                "--api-key-file", keyFile.absolutePath, "--no-webui",
                "-c", "4096", "-b", "128", "-ub", "64",
                "-t", "2", "-np", "1", "-ngl", "0",
            )
            val builder = ProcessBuilder(command)
            builder.directory(File(nativeLibraries))
            builder.environment()["LD_LIBRARY_PATH"] = nativeLibraries
            builder.redirectErrorStream(true)
            builder.redirectOutput(File(exchange, "server.log"))
            process = builder.start()
            response.put("port", port)
        } catch (_: Exception) {
            response.put("error", "Não foi possível iniciar o motor de IA no dispositivo.")
        }
        val temporary = File(exchange, "response.tmp")
        temporary.writeText(response.toString())
        temporary.renameTo(File(exchange, "response.json"))
    }
}
