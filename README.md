# MyOllama Mobile

Aplicativo Python/Flet para Android: chat, histórico SQLite, editor de texto e agente com ferramentas de arquivos. Mantém o tema escuro/verde do exemplo original. `backups/main.original.py` é a cópia do código encontrado; `REDAME.md` foi preservado.

## Testar no computador agora

Abra `INICIAR.bat` para executar a interface. Para desenvolver com o recarregamento do Flet, use `DESENVOLVER.bat`. Edite principalmente `src/main.py` (tela) e `src/core.py` (agente, arquivos e servidor). O `.venv-build` é separado do `.venv` original.

O seletor **Conexão de IA** começa em **MyOllama local**. No Windows, esse modo inicia o Ollama instalado se necessário e pode escolher o modelo automaticamente. Use **Listar modelos** para escolher entre os modelos instalados. Em um PC novo, instale o Ollama e baixe um modelo uma vez. No Android, a lista mostra os modelos expostos pelo llama-server. O comando Termux deste guia carrega um único GGUF por vez.

O tema inicial é **Matrix**, com opções **Meia-noite** e **Claro**. Use **Conversa** para conversar e **Work** para abrir o editor e usar as ferramentas de arquivos com IA local. O aplicativo guarda o tema, o modo e a escolha de modelo local.

Em **API externa**, selecione OpenAI, Gemini, Claude, Ollama Cloud ou **Outro (compatível com OpenAI)**. Digite o identificador do modelo e a chave. Para outro provedor, informe a URL base HTTPS (por exemplo, a URL terminada em `/v1`, sem `/chat/completions`). O conector genérico usa autenticação Bearer e o formato Chat Completions. Serviços com outros formatos ou métodos de autenticação precisam de um conector próprio.

O teste externo envia uma mensagem curta e pode gerar cobrança. A chave e o histórico externo ficam na sessão. As ferramentas de arquivos do agente funcionam nos modos locais. Para testar a gravação manual, expanda **Arquivos privados** e clique em **Revisar gravação**.

## O que significa local nesta versão

O APK executa a interface e o agente Python. O modelo GGUF executa **no mesmo celular**, em um processo `llama-server` dentro do **Termux**. A comunicação usa exclusivamente `http://127.0.0.1:8080`, com proxies e redirecionamentos desabilitados. Não há fallback para nuvem ou respostas simuladas. A instalação inicial e o download do modelo exigem internet; depois, a inferência pode funcionar offline.

Não é um APK autossuficiente com llama.cpp embutido. O Termux e o servidor precisam estar em execução. Não foi fornecido código MyOllama nem contrato de sua API: o nome do projeto foi preservado, mas o backend implementado é a API OpenAI compatível do llama.cpp, não uma integração inventada com MyOllama. `llama-cpp-python` não foi incluído como se tivesse wheel Android garantida.

## Preparar o computador

Use Python 3.12 instalado com o launcher `py`. O ambiente `.venv` antigo permanece intacto; ele apontava para um Python da Microsoft Store que não pôde ser iniciado nesta sessão.

No PowerShell, na pasta do projeto:

```powershell
py -3.12 -m venv .venv-build
.\.venv-build\Scripts\python.exe -m pip install 'flet[all]==1.1.2'
.\.venv-build\Scripts\python.exe main.py
```

No modo local, o cliente conecta somente a `127.0.0.1`. No Windows o serviço é o Ollama e no Android é o llama-server do Termux.

## Preparar a IA no Android

Instale Termux a partir de uma distribuição oficial indicada em https://termux.dev . Dentro dele:

```bash
pkg update
pkg install git cmake clang make libandroid-spawn
git clone --depth 1 https://github.com/ggml-org/llama.cpp "$HOME/llama.cpp"
cd "$HOME/llama.cpp"
git rev-parse HEAD > "$HOME/llama-cpp-revision.txt"
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DGGML_OPENMP=OFF -DLLAMA_OPENSSL=OFF
cmake --build build --target llama-server -j2
```

Copie um modelo GGUF de chat/instruct, com licença apropriada, para o diretório privado do Termux, por exemplo `~/models/modelo.gguf`. O modelo não acompanha o projeto. Para copiar de Downloads, execute `termux-setup-storage`, autorize o acesso e copie o arquivo com `cp ~/storage/downloads/modelo.gguf ~/models/` depois de criar a pasta. Não execute arquivos de fontes desconhecidas.

Inicie:

```bash
~/llama.cpp/build/bin/llama-server -m ~/models/modelo.gguf --alias local --host 127.0.0.1 --port 8080 -c 4096 -t 2 -np 1 --jinja
```

Alternativamente, copie `scripts/start-android.sh` ao Termux e passe o caminho do modelo. Não use `--host 0.0.0.0`: isso exporia o serviço na rede. Abra o APK e toque em **Testar conexão**. A porta pode ser alterada na interface, mas o endereço permanece local. O endpoint local não possui autenticação: outros apps com acesso à rede local podem tentar acessá-lo; não envie segredos e encerre o servidor quando terminar.

Para 4–6 GB de RAM, experimente primeiro um GGUF instruct de 0,5B a 1,5B em Q4. Isso é uma faixa inicial, sem garantia de caber ou ser rápido. Contexto, arquitetura e outros apps também consomem memória. Modelos pequenos podem não seguir o protocolo de ferramentas; o app só executa JSON estrito permitido. JSON em blocos Markdown é exibido como texto. Nenhum comando de shell é executado pelo agente.

Se o Android matar o Termux, mantenha-o ativo e confira as configurações de bateria. Aquecimento, lentidão e encerramento por falta de memória dependem do aparelho. Não há serviço Android próprio ou reinício automático do servidor nesta versão. Registre a revisão compilada para reproduzir o ambiente: o clone acima usa a versão atual do upstream.

## Usar arquivos

- O agente pode listar até 100 arquivos, ler texto UTF-8 e propor gravações de até 64 KB.
- Todas as gravações, inclusive pelo editor, mostram o destino e o conteúdo completo para aprovação.
- Aprovar grava; recusar não altera arquivos. Uma verificação de hash impede substituir um arquivo alterado desde a proposta.
- O acesso fica restrito a `workspace` no armazenamento privado do aplicativo. Caminhos absolutos, `..`, nomes especiais e links são bloqueados. Não há shell, exclusão ou acesso amplo ao celular.
- Esta proteção considera que somente o app modifica seu diretório privado. Não constitui defesa contra outro processo privilegiado alterando caminhos simultaneamente.
- Não há importação/exportação pelo seletor Android nesta versão. Os arquivos do PC não são automaticamente incluídos nem acessíveis ao APK.
- Histórico e arquivos ficam no diretório `FLET_APP_STORAGE_DATA`; nos atalhos de desktop e na execução direta há fallback para `.local-data` dentro do projeto. Histórico não é criptografado e a tela carrega as últimas 40 mensagens. Apagar histórico preserva os arquivos. Desinstalar o app pode apagar ambos.
- Propostas pendentes não persistem: fechar o app descarta a proposta sem gravar. Não há cancelamento de inferência em curso; a requisição tem timeout de 180 s.
- O contexto enviado é limitado por caracteres, não tokens. Pedidos, arquivos ou conversas grandes podem ser truncados; se o modelo reclamar de contexto, reduza o pedido. O agente permite no máximo quatro rodadas de ferramenta por envio.

## Gerar APK

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build-apk.ps1
```

O script cria um ambiente separado, instala Flet fixado, executa testes e chama `flet build apk --yes`. Requer internet, espaço em disco, Flutter compatível, JDK 17 e Android SDK. O Flet pode baixar ferramentas ausentes e solicitar licenças do Android. O script não instala nem altera o `.venv` anterior. O destino configurado é Android 9+ ARM64; verifique a arquitetura do celular.

O resultado esperado é `build/apk/*.apk`. O projeto fonte não é um APK. Não declare um APK pronto sem o build terminar e o arquivo existir. O APK não inclui Termux nem GGUF. Antes de publicar, configure sua chave de assinatura e guarde-a; não publique com credenciais ou assinatura de desenvolvimento. Para Play Store, revise requisitos vigentes e use AAB.

O manifesto permite HTTP para a conexão localhost e desabilita backup automático. O cliente Python restringe o destino ao loopback. Não há permissão de armazenamento amplo.

## Testes

```powershell
.\.venv-build\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes cobrem caminhos perigosos, tamanho de arquivo, conflitos, histórico persistente, protocolo HTTP com servidor de teste, bloqueio de redirects, propostas sem gravação automática e aprovação/recusa nos controles Flet. O teste de symlink pode ser ignorado quando o Windows não permite criá-lo. O teste da interface não substitui teste visual no aparelho.

Validação final no Android: instalar APK; iniciar servidor e testar conexão; conversar; pedir para criar `teste.txt`; recusar e confirmar que não existe; pedir novamente e aprovar; ler o arquivo; reiniciar o app e conferir histórico; testar em modo avião depois de baixar tudo. Sem dispositivo/modelo, a qualidade da geração e o consumo de RAM permanecem não verificados.

## Referências oficiais

- https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md
- https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- https://flet.dev/docs/publish/android/
- https://flet.dev/docs/cookbook/read-and-write-files/
