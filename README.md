# 🎙️ Gerador de Áudio Neural com IA (Edge-TTS)

Este projeto é uma ferramenta profissional em Python para converter arquivos de texto (`.txt`, `.md`, `.docx`, `.pdf`) em locuções aveludadas e de altíssima qualidade (arquivos `.mp3` ou `.wav`), simulando vozes de locutores reais.

Utiliza internamente o motor do **Edge-TTS** (Vozes Neurais da Microsoft Azure).

---

## 🚀 Como Preparar o Seu Ambiente

Siga os passos abaixo no terminal do Ubuntu (ou outro sistema operacional) para deixar tudo pronto:

**1. Instale as dependências executando o comando:**

```bash
pip install -r requirements.txt
```

*(Isso instalará o motor de voz, leitores de Word/PDF e o gerenciador de variáveis de ambiente).*

---

## ⚙️ Configurações (Arquivo `.env`)

Todo o controle do programa, como qual voz utilizar, estilo e a velocidade, é feito pelo arquivo **`.env`**.
Abra o arquivo `.env` nesta pasta e altere os valores como desejar.

As principais variáveis são:

* `VOZ_ESCOLHIDA`: A voz neural que fará a leitura.
* `VELOCIDADE`: Controla a velocidade da locução (Ex: `"-12%"` deixa um pouco mais lento para dar tom dramático).
* `TOM_DE_VOZ`: Controla se a voz ficará mais grave (Ex: `"-8Hz"`) ou mais aguda.
* `ARQUIVO_DE_ENTRADA`: Nome do arquivo que o script vai tentar ler (Ex: `"meu_texto.txt"` ou `"livro.pdf"`).
* `ARQUIVO_DE_SAIDA`: Nome final do áudio gerado (Ex: `"locucao_final.mp3"`).

### 🗣️ Opções de Vozes (Português - BR)

* **`pt-BR-AntonioNeural`**: Voz masculina. Grave, tom de locutor/narrador clássico. Excelente com tom ajustado para `-8Hz`.
* **`pt-BR-FranciscaNeural`**: Voz feminina. Calorosa, amigável, excelente para histórias infantis ou conversas.
* **`pt-BR-ThalitaNeural`**: Voz feminina. Um pouco mais jovem e dinâmica.

---

## ▶️ Como Gerar o Seu Áudio (Passo a Passo)

1. **Prepare o Texto:** Salve o arquivo que você quer ler (pode ser `.txt`, `.md`, `.docx` ou `.pdf`) nesta mesma pasta.
2. **Ajuste o `.env`:** Abra o arquivo `.env` e confirme se o nome em `ARQUIVO_DE_ENTRADA` bate exatamente com o nome do seu arquivo real.
3. **Execute o Script:**
   Abra o seu terminal na pasta do projeto e rode o comando:

   ```bash
   python3 gerador_de_udio_edge_tts.py
   ```

   *(Ou ative o play diretamente na sua IDE).*
4. **Ouça o Resultado:** Assim que o terminal avisar `✅ Sucesso!`, o arquivo de áudio aparecerá na sua pasta. Divirta-se!

---

## 📈 Próximos Passos (Evolução)

* O arquivo `.env` já prevê o uso de `MAX_WORKERS`. Essa função servirá no futuro para fatiar textos gigantescos (livros inteiros) e processar vários capítulos ao mesmo tempo em velocidade extrema!
