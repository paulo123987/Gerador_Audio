# 🎙️ Gerador de Áudio Neural com IA (Edge-TTS) — v2.1

Ferramenta profissional em Python para converter arquivos de texto (`.txt`, `.md`, `.docx`, `.pdf`) em locuções de altíssima qualidade (`.mp3`, `.wav` ou `.flac`), simulando vozes de locutores reais.

Utiliza o motor **Edge-TTS** (Vozes Neurais da Microsoft Azure) com geração **paralela por capítulos**, concatenação profissional via **ffmpeg** e suporte nativo a **textos bíblicos**.

---

## ✨ Funcionalidades

- 🗂️ **Lê 4 formatos:** `.txt`, `.md`, `.docx` e `.pdf`
- 🎵 **Exporta em 3 formatos:** `.mp3` (até 320kbps), `.wav` (44.1 kHz / 16-bit) e `.flac` (lossless comprimido)
- 📖 **Suporte a textos bíblicos:** converte `9:11` → *"capítulo nove, versículo onze"* automaticamente, evitando que a voz leia como horário
- 📚 **Splitter inteligente:** divide livros em capítulos automaticamente pelos títulos (`Capítulo`, `Parte`, `Prefácio`, `Introdução`, etc.)
- ⚡ **Geração paralela:** múltiplos capítulos gerados ao mesmo tempo via `MAX_WORKERS`
- 🔗 **Concatenação profissional:** une todos os chunks em um único arquivo final com ffmpeg
- ✅ **Validação antecipada:** verifica o `.env` antes de qualquer chamada à API, reportando erros com clareza

---

## 🛠️ Pré-requisitos

Além das bibliotecas Python, o **ffmpeg** precisa estar instalado no sistema (usado para concatenar e converter áudio):

```bash
sudo apt install ffmpeg
```

---

## 🚀 Como Preparar o Ambiente

**Instale as dependências Python:**

```bash
pip install -r requirements.txt
```

*(Instala o motor de voz, leitores de Word/PDF e o gerenciador de variáveis de ambiente.)*

---

## ⚙️ Configurações (Arquivo `.env`)

Todo o controle do programa é feito pelo arquivo **`.env`**. Abra-o e ajuste os valores conforme desejado.

### Variáveis disponíveis

| Variável | Descrição | Exemplo |
|---|---|---|
| `VOZ_ESCOLHIDA` | Voz neural que fará a leitura | `pt-BR-AntonioNeural` |
| `VELOCIDADE` | Velocidade da locução. Formato: `[+-]N%` | `-12%` (mais lento) |
| `TOM_DE_VOZ` | Tom/pitch da voz. Formato: `[+-]NHz` | `-8Hz` (mais grave) |
| `ARQUIVO_DE_ENTRADA` | Arquivo de texto a ser lido | `meu_livro.md` |
| `ARQUIVO_DE_SAIDA` | Nome do áudio final gerado | `locucao_final.mp3` |
| `QUALIDADE_MP3` | Bitrate do MP3 final (ignorado para WAV/FLAC) | `192k` ou `320k` |
| `USAR_FORMATO_BIBLICO` | Converte `X:Y` em texto falado (ex: `9:11` → capítulo/versículo) | `true` |
| `MAX_WORKERS` | Capítulos gerados **em paralelo** simultaneamente | `3` (recomendado: 2–4) |

### 🎵 Comparativo de Formatos de Saída

| Formato | Extensão | Qualidade | Tamanho (10h de áudio) | Quando usar |
|---|---|---|---|---|
| **MP3 128k** | `.mp3` | Boa | ~85 MB | Distribuição/ streaming |
| **MP3 192k** | `.mp3` | Profissional ⭐ | ~130 MB | Uso geral recomendado |
| **MP3 320k** | `.mp3` | Máxima MP3 | ~215 MB | Masterização |
| **FLAC** | `.flac` | Lossless ✅ | ~450 MB | Arquivamento sem perda |
| **WAV** | `.wav` | Lossless ✅ | ~750 MB–1.5 GB | Edição de áudio profissional |

> ⚠️ **Atenção sobre WAV:** o formato WAV é PCM bruto (sem compressão). Um audiolivro longo pode gerar facilmente **1–2 GB**. Se você quer qualidade lossless com arquivo menor, use **FLAC** — qualidade idêntica ao WAV com ≈60% do tamanho.

### 🗣️ Vozes disponíveis (Português - BR)

| Voz | Perfil |
|---|---|
| `pt-BR-AntonioNeural` | Masculina. Grave, tom de locutor/narrador clássico. |
| `pt-BR-FranciscaNeural` | Feminina. Calorosa, amigável. Ótima para histórias. |
| `pt-BR-ThalitaNeural` | Feminina. Jovem e dinâmica. |

---

## 📖 Suporte a Textos Bíblicos

Quando `USAR_FORMATO_BIBLICO="true"` (padrão), o script detecta e converte automaticamente referências no formato `Capítulo:Versículo` **antes** de enviar o texto ao motor de voz:

| Texto original | Como a voz leria (❌ sem correção) | Como a voz lê (✅ com correção) |
|---|---|---|
| `9:11` | *nove horas e onze minutos* | *capítulo nove, versículo onze* |
| `10:12` | *dez horas e doze minutos* | *capítulo dez, versículo doze* |
| `24:40` | *vinte e quatro horas e quarenta minutos* | *capítulo vinte e quatro, versículo quarenta* |
| `João 3:16` | *João três horas e dezesseis minutos* | *João capítulo três, versículo dezesseis* |
| `Salmos 119:105` | *cento e dezenove horas...* | *capítulo cento e dezenove, versículo cento e cinco* |

> **Dica:** Defina `USAR_FORMATO_BIBLICO="false"` se o seu texto **não** for bíblico e contiver referências numéricas do tipo `X:Y` com outro significado.

---

## ▶️ Como Gerar o Seu Áudio (Passo a Passo)

1. **Prepare o arquivo de texto** (`.txt`, `.md`, `.docx` ou `.pdf`) e salve na pasta do projeto.
2. **Ajuste o `.env`:** confirme que `ARQUIVO_DE_ENTRADA` bate exatamente com o nome do seu arquivo.
3. **Execute o script:**

   ```bash
   python3 gerador_de_audio_edge_tts.py
   ```

4. O terminal mostrará os capítulos detectados e o progresso em tempo real:

   ```
   ====================================================
      🎙️  Gerador de Áudio Neural com IA — v2.0
   ====================================================

   📚 5 capítulo(s)/parte(s) detectado(s):
      [01] Introdução                          (1,234 chars)
      [02] Capítulo 1 — O Início               (4,567 chars)
      ...

   🔊 Gerando áudio (3 em paralelo)...
     [1/5] 🎙️  'Introdução'
     [2/5] 🎙️  'Capítulo 1 — O Início'
     [3/5] 🎙️  'Capítulo 2 — O Meio'
     [1/5] ✅ chunk MP3 pronto.
     ...

   🔗 Concatenando 5 chunk(s) → 'locucao_final.mp3'...

   ✅ Concluído! 'locucao_final.mp3' (45.2 MB)
   ```

5. **Ouça o resultado!** O arquivo final aparecerá na pasta do projeto.

---

## 📚 Como o Splitter de Capítulos Funciona

O script divide automaticamente o texto em capítulos detectando palavras-chave no início das linhas:

> `Capítulo`, `CAPÍTULO`, `Parte`, `PARTE`, `Cap.`, `Prefácio`, `Introdução`, `Conclusão`, `Epílogo`

**Para arquivos sem títulos** (ex.: PDFs de artigos), o script usa um fallback automático que agrupa blocos de parágrafos de ~6.000 caracteres, nunca cortando no meio de uma frase.

Cada capítulo é processado como um chunk independente, permitindo a geração paralela.

---

## ⚡ Paralelismo com MAX_WORKERS

O `MAX_WORKERS` controla quantos capítulos são enviados à API da Microsoft **ao mesmo tempo**:

```
Livro → [Cap.1] [Cap.2] [Cap.3]  ← gerados simultaneamente (MAX_WORKERS=3)
                ↓
        [chunk_1.mp3] [chunk_2.mp3] [chunk_3.mp3]
                ↓
         locucao_final.mp3  ← concatenado pelo ffmpeg
```

> **Recomendação:** use entre `2` e `4`. Valores acima de `5` podem ser bloqueados temporariamente pela API da Microsoft.

---

## 🗂️ Estrutura do Projeto

```
Gerador_Audio/
├── gerador_de_audio_edge_tts.py   # Script principal (v2.1)
├── .env                           # Configurações (não vai ao git)
├── .gitignore                     # Protege .env, áudios e .venv
├── requirements.txt               # Dependências Python
└── README.md                      # Esta documentação
```

---

## 📦 Dependências

| Biblioteca | Uso |
|---|---|
| `edge-tts` | Motor de voz neural (Microsoft Azure) |
| `python-docx` | Leitura de arquivos `.docx` |
| `pdfplumber` | Leitura de arquivos `.pdf` com alta precisão |
| `python-dotenv` | Carregamento de variáveis do `.env` |
| `ffmpeg` *(sistema)* | Concatenação e conversão de áudio |

---

## 📋 Histórico de Versões

| Versão | O que mudou |
|---|---|
| **v2.1** | Suporte a FLAC (lossless comprimido), normalização de referências bíblicas (`X:Y` → texto falado), aviso claro sobre tamanho do WAV |
| **v2.0** | Geração paralela por capítulos (`MAX_WORKERS`), splitter inteligente, concatenação via ffmpeg, validação antecipada do `.env` |
| **v1.0** | Geração sequencial básica com edge-tts |
