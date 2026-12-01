# MyOllama Mobile

Chat em português para Android, com modelos GGUF executados no dispositivo. O aplicativo guarda o histórico local e vem com o tema Matrix.

## Usar no Android

1. Instale `build/apk-simple/myollama-mobile.apk` como atualização do MyOllama Mobile.
2. Abra o app e toque em **Baixar modelo rápido**. A primeira preparação baixa cerca de 491 MB. Reserve pelo menos 700 MB livres para a instalação e o modelo.
3. Quando aparecer **Modelo pronto**, escreva uma mensagem e toque em **Enviar**. Depois do download, o modo local pode ser usado offline.

O APK inclui o motor llama.cpp ARM64 e inicia a inferência na primeira mensagem. O modelo inicial é o [Qwen2.5 0.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF). O aplicativo verifica o tamanho e o SHA-256 antes de disponibilizar o modelo. A primeira resposta pode demorar mais porque o modelo está carregando. Conversas longas e tarefas complexas podem exigir um modelo maior.

## Configurações avançadas

- **Importar GGUF** abre o seletor do Android. Escolha um arquivo GGUF de chat ou instruct em Downloads. O arquivo é copiado para o armazenamento privado, então é necessário espaço para a importação. Modelos guardados na pasta privada de outro app precisam estar disponíveis no seletor de arquivos para serem importados.
- **Modelo local** permite escolher um modelo importado ou voltar para **Automático**, que usa o modelo rápido.
- **Conexão de IA** oferece MyOllama local, Ollama no dispositivo e APIs externas. Para API externa, escolha o provedor, o nome do modelo e a chave. **Outro** aceita endpoints HTTPS compatíveis com OpenAI Chat Completions.
- **Tema** oferece Matrix, Meia-noite e Claro. **Work** expõe o editor e as ferramentas de arquivos. As propostas de gravação precisam de aprovação. O chat externo envia mensagens ao provedor, guarda a chave só na sessão e não executa ferramentas de arquivos.

## Rodar no Windows

Abra `INICIAR.bat`. Se o ambiente Python precisar de reparo, rode `INSTALAR_DEPENDENCIAS.bat`. O modo local para Windows usa o Ollama instalado e seleciona um modelo disponível. O motor embutido nesta versão do APK é exclusivo do Android.

## Gerar e testar o APK

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build-apk.ps1
```

O script baixa o [runtime oficial llama.cpp b12244](https://github.com/ggml-org/llama.cpp/releases/tag/b12244), valida o hash e o incorpora ao APK usando o Flet. Requer Flutter, JDK e SDK Android. O APK fica em `build/apk-simple` e é destinado a Android 9+ ARM64. O APK de teste usa a assinatura de desenvolvimento.

```powershell
.\.venv-build\Scripts\python.exe -m unittest discover -s tests -v
.\.venv-build\Scripts\ruff.exe check main.py src tests scripts/build-embedded.py
```

Para validar em um tablet, instale a atualização, baixe o modelo, envie uma mensagem, ative o modo avião e envie outra. Em seguida, confira a importação de um GGUF pela tela de configurações avançadas. O arquivo `backups/main.original.py` é a cópia do código original anterior ao aplicativo.
