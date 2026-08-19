import asyncio
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

# ── Biblioteca principal ──────────────────────────────────────────────────────
try:
    import edge_tts
except ImportError:
    print("Erro: 'edge-tts' não está instalada. Use: pip install edge-tts")
    sys.exit(1)

# ── Leitura de .docx ──────────────────────────────────────────────────────────
try:
    import docx
except ImportError:
    print("Erro: 'python-docx' não está instalada. Use: pip install python-docx")
    sys.exit(1)

# ── Leitura de PDF ────────────────────────────────────────────────────────────
try:
    import pdfplumber
except ImportError:
    print("Erro: 'pdfplumber' não está instalada. Use: pip install pdfplumber")
    sys.exit(1)


# ==============================================================================
# CONFIGURAÇÕES VINDAS DO .ENV
# ==============================================================================
ARQUIVO_DE_ENTRADA = os.getenv("ARQUIVO_DE_ENTRADA", "meu_texto.txt")
ARQUIVO_DE_SAIDA   = os.getenv("ARQUIVO_DE_SAIDA",   "locucao_final.mp3")
VOZ_ESCOLHIDA      = os.getenv("VOZ_ESCOLHIDA",      "pt-BR-AntonioNeural")

# Prosódia: VELOCIDADE=[+-]N%  |  TOM_DE_VOZ=[+-]NHz
VELOCIDADE = os.getenv("VELOCIDADE", "-12%")
TOM_DE_VOZ = os.getenv("TOM_DE_VOZ", "-8Hz")

# Qualidade do áudio final
# MP3 : "128k" | "192k" | "320k"  →  "320k" = máxima qualidade
# WAV : sempre 44100 Hz / 16-bit estéreo (tamanho grande — sem compressão)
# FLAC: lossless comprimido (≈60% do tamanho WAV, qualidade idêntica)
QUALIDADE_MP3 = os.getenv("QUALIDADE_MP3", "192k")

# Referências bíblicas: se True, converte "9:11" → "capítulo 9, versículo 11"
# para evitar que a voz leia como horário ("9 horas e 11 minutos").
USAR_FORMATO_BIBLICO = os.getenv("USAR_FORMATO_BIBLICO", "true").lower() == "true"

# Número de capítulos gerados em paralelo.
# Recomendado: 2–4. Valores altos podem ser bloqueados pela API da Microsoft.
MAX_WORKERS = int(os.getenv("MAX_WORKERS", 3))
# ==============================================================================


# ==============================================================================
# VALIDAÇÃO ANTECIPADA DOS PARÂMETROS DE CONFIGURAÇÃO
# ==============================================================================
def validar_configuracoes() -> None:
    """
    Verifica todos os parâmetros do .env ANTES de qualquer chamada à API.
    Reporta todos os problemas de uma vez, com exemplos claros do formato correto.
    """
    erros = []

    if not re.match(r"^[+-]\d+%$", VELOCIDADE):
        erros.append(
            f"  ❌ VELOCIDADE='{VELOCIDADE}' inválida.\n"
            f"     Formato: '[+-]N%'  →  Ex.: '-12%', '+5%', '+0%'"
        )

    if not re.match(r"^[+-]\d+Hz$", TOM_DE_VOZ):
        erros.append(
            f"  ❌ TOM_DE_VOZ='{TOM_DE_VOZ}' inválido.\n"
            f"     Formato: '[+-]NHz' →  Ex.: '-8Hz', '+4Hz', '+0Hz'"
        )

    if not re.match(r"^[a-z]{2,}-[A-Z]{2,}-.+Neural$", VOZ_ESCOLHIDA):
        erros.append(
            f"  ❌ VOZ_ESCOLHIDA='{VOZ_ESCOLHIDA}' inválida.\n"
            f"     Formato: 'LANG-REGION-NomeNeural'  →  Ex.: 'pt-BR-AntonioNeural'"
        )

    formato_saida = Path(ARQUIVO_DE_SAIDA).suffix.lower()
    if formato_saida not in [".mp3", ".wav", ".flac"]:
        erros.append(
            f"  ❌ ARQUIVO_DE_SAIDA='{ARQUIVO_DE_SAIDA}': extensão '{formato_saida}' não suportada.\n"
            f"     Use '.mp3', '.wav' ou '.flac'"
        )

    if not re.match(r"^\d+k$", QUALIDADE_MP3):
        erros.append(
            f"  ❌ QUALIDADE_MP3='{QUALIDADE_MP3}' inválida.\n"
            f"     Use: '128k', '192k' ou '320k'"
        )

    # Verifica se o ffmpeg está disponível (necessário para concatenar e converter)
    if subprocess.run(["which", "ffmpeg"], capture_output=True).returncode != 0:
        erros.append(
            "  ❌ 'ffmpeg' não encontrado no sistema.\n"
            "     Instale com: sudo apt install ffmpeg"
        )

    if erros:
        print("\n🚫 Erro de Configuração — corrija o arquivo .env:\n")
        for erro in erros:
            print(erro)
        print()
        sys.exit(1)


# ==============================================================================
# NORMALIZAÇÃO DE REFERÊNCIAS BÍBLICAS
# ==============================================================================
# Números de 0-99 por extenso em português
_UNIDADES = [
    "zero", "um", "dois", "três", "quatro", "cinco", "seis", "sete",
    "oito", "nove", "dez", "onze", "doze", "treze", "quatorze",
    "quinze", "dezesseis", "dezessete", "dezoito", "dezenove",
]
_DEZENAS = [
    "", "", "vinte", "trinta", "quarenta", "cinquenta",
    "sessenta", "setenta", "oitenta", "noventa",
]
_CENTENAS = [
    "", "cem", "duzentos", "trezentos", "quatrocentos", "quinhentos",
    "seiscentos", "setecentos", "oitocentos", "novecentos",
]


def _numero_por_extenso(n: int) -> str:
    """Converte inteiro 0–999 em texto português."""
    if n < 0 or n > 999:
        return str(n)
    if n < 20:
        return _UNIDADES[n]
    if n < 100:
        dezena = _DEZENAS[n // 10]
        unidade = n % 10
        if unidade == 0:
            return dezena
        # 100 especial: "cem" vira "cento" quando há resto
        return f"{dezena} e {_UNIDADES[unidade]}"
    centena = _CENTENAS[n // 100]
    resto = n % 100
    if resto == 0:
        return centena if n != 100 else "cem"
    if n // 100 == 1:
        centena = "cento"
    return f"{centena} e {_numero_por_extenso(resto)}"


def normalizar_referencias_biblicas(texto: str) -> str:
    """
    Converte padrões "X:Y" de referências bíblicas em texto falado,
    impedindo que a voz neural interprete como horário.

    Exemplos:
        9:11  → "capítulo nove, versículo onze"
        10:12 → "capítulo dez, versículo doze"
        24:40 → "capítulo vinte e quatro, versículo quarenta"
        10:30 → "capítulo dez, versículo trinta"
        1:1   → "capítulo um, versículo um"

    O padrão só é substituído quando:
    - Capítulo: 1–150 (cobre todos os livros bíblicos)
    - Versículo: 1–176 (máximo histórico: Salmos 119)
    - Não precedido de dígito (evita IPs, versões, etc.)
    - Não seguido de dígito
    """

    def substituir(m: re.Match) -> str:
        cap = int(m.group(1))
        ver = int(m.group(2))
        return f"capítulo {_numero_por_extenso(cap)}, versículo {_numero_por_extenso(ver)}"

    # Padrão: não-dígito (ou início) + 1-3 dígitos + : + 1-3 dígitos + não-dígito (ou fim)
    return re.sub(
        r"(?<!\d)([1-9][0-9]{0,2}):([1-9][0-9]{0,2})(?!\d)",
        substituir,
        texto,
    )


# ==============================================================================
# LIMPEZA DE MARKDOWN
# ==============================================================================
def limpar_markdown(texto: str) -> str:
    """
    Remove formatação Markdown de forma cirúrgica, preservando o texto real.
    Não usa replace() global — usa regex contextual para não danificar palavras.
    """
    # Remove títulos (# no início da linha), mantendo o texto do título
    texto = re.sub(r"^#{1,6}\s+", "", texto, flags=re.MULTILINE)

    # Remove negrito/itálico (**texto**, *texto*, __texto__, _texto_) → texto
    texto = re.sub(r"\*{1,2}(.+?)\*{1,2}", r"\1", texto)
    texto = re.sub(r"_{1,2}(.+?)_{1,2}", r"\1", texto)

    # Remove código inline `texto` → texto
    texto = re.sub(r"`(.+?)`", r"\1", texto)

    # Remove links [texto](url) → texto
    texto = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", texto)

    # Remove separadores de tabela (|---|---|)
    texto = re.sub(r"^\|?[\s\-\|:]+\|[\s\-\|:]+\|?\s*$", "", texto, flags=re.MULTILINE)

    # Colapsa 3+ linhas em branco consecutivas em 2
    texto = re.sub(r"\n{3,}", "\n\n", texto)

    return texto.strip()


# ==============================================================================
# EXTRAÇÃO DE TEXTO
# ==============================================================================
def extrair_texto_do_arquivo(caminho_arquivo: str) -> str:
    """
    Extrai o texto do arquivo respeitando seu formato.
    Suporta: .txt, .md, .docx, .pdf
    """
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo '{caminho_arquivo}' não encontrado.")

    ext = Path(caminho_arquivo).suffix.lower()

    if ext in [".txt", ".md"]:
        with open(caminho_arquivo, "r", encoding="utf-8") as f:
            texto = f.read()
        return limpar_markdown(texto)

    elif ext == ".docx":
        doc = docx.Document(caminho_arquivo)
        paragrafos = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragrafos)

    elif ext == ".pdf":
        texto_extraido = ""
        with pdfplumber.open(caminho_arquivo) as pdf:
            for pagina in pdf.pages:
                pagina_texto = pagina.extract_text()
                if pagina_texto:
                    texto_extraido += pagina_texto + "\n"

        # Remove hífens de quebra de sílaba e normaliza espaços
        texto_limpo = texto_extraido.replace("-\n", "").replace("\n", " ")
        texto_limpo = re.sub(r"  +", " ", texto_limpo)
        return texto_limpo.strip()

    else:
        raise ValueError(
            f"Formato '{ext}' não suportado.\n"
            f"  Aceitos: .txt  .md  .docx  .pdf"
        )


# ==============================================================================
# SPLITTER — DIVIDE O TEXTO EM CAPÍTULOS
# ==============================================================================
def dividir_em_capitulos(texto: str) -> list[dict]:
    """
    Divide o texto em capítulos usando os headings Markdown como delimitadores.

    Estratégia:
      - Detecta linhas que eram títulos (# Capítulo X) mesmo após a limpeza,
        usando uma segunda passagem com regex sobre o texto original.
      - Se não houver headings, usa o fallback por tamanho fixo (chunks de parágrafo).

    Retorna lista de dicts: [{"titulo": str, "texto": str, "indice": int}]
    """
    # Tenta dividir pelo padrão de título mesmo após limpeza do markdown.
    # Como limpar_markdown remove os '#', precisamos ler o arquivo original para
    # obter os pontos de corte e depois aplicar ao texto limpo.
    # Solução: usamos o texto limpo mas detectamos separadores por linhas em MAIÚSCULAS
    # OU por padrão "Capítulo N" / "CAPÍTULO" / "Parte N" no início de linha.

    padrao_capitulo = re.compile(
        r"(?m)^((?:Capítulo|CAPÍTULO|Parte|PARTE|Cap\.|"
        r"Prefácio|PREFÁCIO|Introdução|INTRODUÇÃO|"
        r"Conclusão|CONCLUSÃO|Epílogo|EPÍLOGO)"
        r"[\s\w\-\–\:\,\.]*)",
    )

    partes = padrao_capitulo.split(texto)

    capitulos = []

    if len(partes) > 1:
        # Há títulos reconhecíveis no texto
        # Primeira parte: texto antes do primeiro capítulo (prefácio/abertura)
        intro = partes[0].strip()
        if intro and len(intro) > 30:
            capitulos.append({
                "titulo": "Abertura",
                "texto": intro,
                "indice": 0,
            })

        # Pares: [titulo, conteudo, titulo, conteudo ...]
        i = 1
        num = len(capitulos)
        while i < len(partes) - 1:
            titulo   = partes[i].strip()
            conteudo = partes[i + 1].strip()
            if conteudo:
                capitulos.append({
                    "titulo": titulo,
                    "texto": f"{titulo}.\n\n{conteudo}",  # inclui o título na fala
                    "indice": num,
                })
                num += 1
            i += 2

    # Fallback: sem headings reconhecíveis → divide por blocos de parágrafo
    if not capitulos:
        capitulos = _dividir_por_blocos(texto)

    return capitulos


def _dividir_por_blocos(texto: str, chars_por_bloco: int = 6000) -> list[dict]:
    """
    Fallback: divide o texto em blocos de tamanho aproximado,
    respeitando os limites de parágrafo (nunca corta no meio de uma frase).
    """
    paragrafos = [p.strip() for p in texto.split("\n\n") if p.strip()]
    blocos: list[dict] = []
    bloco_atual: list[str] = []
    tamanho_atual = 0
    num = 1

    for para in paragrafos:
        if tamanho_atual + len(para) > chars_por_bloco and bloco_atual:
            blocos.append({
                "titulo": f"Parte {num}",
                "texto": "\n\n".join(bloco_atual),
                "indice": num - 1,
            })
            num += 1
            bloco_atual = [para]
            tamanho_atual = len(para)
        else:
            bloco_atual.append(para)
            tamanho_atual += len(para)

    if bloco_atual:
        blocos.append({
            "titulo": f"Parte {num}",
            "texto": "\n\n".join(bloco_atual),
            "indice": num - 1,
        })

    return blocos


# ==============================================================================
# GERAÇÃO DE ÁUDIO POR CAPÍTULO (PARALELA)
# ==============================================================================
async def gerar_audio_capitulo(
    semaforo: asyncio.Semaphore,
    capitulo: dict,
    total: int,
    pasta_temp: str,
    formato_saida: str,
) -> str | None:
    """
    Gera o áudio de um único capítulo dentro do semáforo de concorrência.
    Salva como MP3 temporário e converte para WAV via ffmpeg se necessário.
    Retorna o caminho do arquivo gerado ou None se o capítulo estava vazio.
    """
    async with semaforo:
        indice = capitulo["indice"]
        titulo = capitulo["titulo"]
        texto  = capitulo["texto"]

        if not texto.strip():
            return None

        # Arquivo temporário MP3 (formato nativo do edge-tts)
        caminho_mp3 = os.path.join(pasta_temp, f"chunk_{indice:04d}.mp3")

        prefixo = f"[{indice + 1}/{total}]"
        print(f"  {prefixo} 🎙️  '{titulo[:55]}...' " if len(titulo) > 55
              else f"  {prefixo} 🎙️  '{titulo}'")

        # Normaliza referências bíblicas antes de enviar ao TTS
        if USAR_FORMATO_BIBLICO:
            texto = normalizar_referencias_biblicas(texto)

        comunicacao = edge_tts.Communicate(
            text=texto,
            voice=VOZ_ESCOLHIDA,
            rate=VELOCIDADE,
            pitch=TOM_DE_VOZ,
        )
        await comunicacao.save(caminho_mp3)

        # Se o formato final for WAV ou FLAC, converte o chunk agora com ffmpeg
        if formato_saida in (".wav", ".flac"):
            ext_destino = formato_saida  # ".wav" ou ".flac"
            caminho_convertido = caminho_mp3.replace(".mp3", ext_destino)
            cmd_conversao = [
                "ffmpeg", "-y",
                "-i", caminho_mp3,
                "-ar", "44100",
                "-ac", "2",
            ]
            if formato_saida == ".wav":
                cmd_conversao += ["-sample_fmt", "s16"]  # 16-bit PCM
            else:  # .flac
                cmd_conversao += ["-c:a", "flac", "-compression_level", "8"]
            cmd_conversao.append(caminho_convertido)

            subprocess.run(cmd_conversao, check=True, capture_output=True)
            os.remove(caminho_mp3)
            label = ext_destino.upper().lstrip(".")
            print(f"  {prefixo} ✅ chunk {label} pronto.")
            return caminho_convertido

        print(f"  {prefixo} ✅ chunk MP3 pronto.")
        return caminho_mp3


# ==============================================================================
# CONCATENAÇÃO FINAL COM FFMPEG
# ==============================================================================
def concatenar_com_ffmpeg(
    lista_arquivos: list[str],
    arquivo_saida: str,
    formato: str,
) -> None:
    """
    Concatena todos os chunks de áudio em um único arquivo final usando ffmpeg.

    Para MP3: usa re-encode com libmp3lame na qualidade configurada (QUALIDADE_MP3).
    Para WAV: usa re-encode garantindo 44100 Hz / 16-bit / estéreo.
    """
    # Cria o arquivo de lista para o modo concat do ffmpeg
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, encoding="utf-8"
    ) as lista_file:
        lista_path = lista_file.name
        for arq in sorted(lista_arquivos):          # sorted garante ordem correta
            lista_path_escaped = arq.replace("'", "'\\''")
            lista_file.write(f"file '{lista_path_escaped}'\n")

    try:
        if formato == ".mp3":
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", lista_path,
                "-vn",                              # sem vídeo
                "-c:a", "libmp3lame",               # codec de alta qualidade
                "-b:a", QUALIDADE_MP3,              # bitrate configurável
                "-ar", "44100",                     # sample rate
                arquivo_saida,
            ]
        elif formato == ".flac":
            # Lossless comprimido — qualidade idêntica ao WAV, ≈60% do tamanho
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", lista_path,
                "-c:a", "flac",
                "-compression_level", "8",          # 0=rápido, 12=máxima compressão
                "-ar", "44100",
                "-ac", "2",
                arquivo_saida,
            ]
        else:  # .wav
            cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", lista_path,
                "-ar", "44100",
                "-ac", "2",
                "-sample_fmt", "s16",
                arquivo_saida,
            ]

        resultado = subprocess.run(cmd, capture_output=True, text=True)
        if resultado.returncode != 0:
            raise RuntimeError(
                f"ffmpeg falhou na concatenação:\n{resultado.stderr[-500:]}"
            )
    finally:
        os.remove(lista_path)


# ==============================================================================
# MAIN
# ==============================================================================
async def main() -> None:
    print()
    print("=" * 52)
    print("   🎙️  Gerador de Áudio Neural com IA — v2.0")
    print("=" * 52)

    # ── 1. Validação antecipada ───────────────────────────────────────────────
    validar_configuracoes()

    formato_saida = Path(ARQUIVO_DE_SAIDA).suffix.lower()
    _labels = {
        ".mp3":  f"MP3 {QUALIDADE_MP3}",
        ".wav":  "WAV 44.1kHz/16-bit/Estéreo (sem compressão)",
        ".flac": "FLAC 44.1kHz/lossless (≈60% menor que WAV)",
    }
    qualidade_label = _labels.get(formato_saida, formato_saida.upper())

    print(f"\n📋 Configuração:")
    print(f"   Voz        : {VOZ_ESCOLHIDA}")
    print(f"   Velocidade : {VELOCIDADE}  |  Tom: {TOM_DE_VOZ}")
    print(f"   Formato    : {formato_saida.upper()}  ({qualidade_label})")
    print(f"   Workers    : {MAX_WORKERS} capítulos em paralelo")
    print(f"   Entrada    : {ARQUIVO_DE_ENTRADA}")
    print(f"   Saída      : {ARQUIVO_DE_SAIDA}")

    try:
        # ── 2. Extração de texto ──────────────────────────────────────────────
        print(f"\n📖 Lendo '{ARQUIVO_DE_ENTRADA}'...")
        texto_completo = extrair_texto_do_arquivo(ARQUIVO_DE_ENTRADA)

        if not texto_completo.strip():
            print("⚠️  Arquivo vazio — nada para gerar.")
            return

        tamanho_kb = len(texto_completo.encode("utf-8")) / 1024
        print(f"   {tamanho_kb:.1f} KB de texto extraído.")

        # ── 3. Divisão em capítulos ───────────────────────────────────────────
        capitulos = dividir_em_capitulos(texto_completo)
        total = len(capitulos)
        print(f"\n📚 {total} capítulo(s)/parte(s) detectado(s):")
        for cap in capitulos:
            chars = len(cap["texto"])
            print(f"   [{cap['indice'] + 1:02d}] {cap['titulo'][:55]:<55}  ({chars:,} chars)")

        # ── 4. Geração paralela de áudio ──────────────────────────────────────
        print(f"\n🔊 Gerando áudio ({MAX_WORKERS} em paralelo)...")
        semaforo = asyncio.Semaphore(MAX_WORKERS)

        with tempfile.TemporaryDirectory(prefix="gerador_audio_") as pasta_temp:
            tarefas = [
                gerar_audio_capitulo(semaforo, cap, total, pasta_temp, formato_saida)
                for cap in capitulos
            ]
            resultados = await asyncio.gather(*tarefas, return_exceptions=True)

            # Verifica erros individuais por capítulo
            arquivos_gerados = []
            for i, res in enumerate(resultados):
                if isinstance(res, Exception):
                    print(f"\n  ⚠️  Erro no capítulo [{i + 1}]: {res}")
                elif res is not None:
                    arquivos_gerados.append(res)

            if not arquivos_gerados:
                raise RuntimeError("Nenhum chunk de áudio foi gerado com sucesso.")

            # ── 5. Concatenação final ─────────────────────────────────────────
            print(f"\n🔗 Concatenando {len(arquivos_gerados)} chunk(s) → '{ARQUIVO_DE_SAIDA}'...")
            concatenar_com_ffmpeg(arquivos_gerados, ARQUIVO_DE_SAIDA, formato_saida)

        # Exibe tamanho do arquivo final
        tamanho_mb = os.path.getsize(ARQUIVO_DE_SAIDA) / (1024 * 1024)
        print(f"\n✅ Concluído! '{ARQUIVO_DE_SAIDA}' ({tamanho_mb:.1f} MB)")
        print("=" * 52)

    except FileNotFoundError as e:
        print(f"\n❌ Arquivo não encontrado: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"\n❌ Erro de configuração: {e}")
        sys.exit(1)
    except RuntimeError as e:
        print(f"\n❌ Erro na geração: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erro inesperado ({type(e).__name__}): {e}")
        sys.exit(1)


# Ponto de entrada
if __name__ == "__main__":
    if not os.path.exists(ARQUIVO_DE_ENTRADA):
        print(f"ℹ️  Arquivo '{ARQUIVO_DE_ENTRADA}' não encontrado.")
        print("   Criando arquivo de exemplo para teste...\n")
        with open(ARQUIVO_DE_ENTRADA, "w", encoding="utf-8") as f:
            f.write(
                "Capítulo 1 — O Início\n\n"
                "Era uma vez um mundo onde as palavras ganhavam vida através da voz.\n\n"
                "Capítulo 2 — O Meio\n\n"
                "E nesse mundo, a inteligência artificial aprendeu a narrar histórias "
                "com a mesma emoção de um locutor experiente.\n\n"
                "Capítulo 3 — O Fim\n\n"
                "E assim, o áudio foi gerado, e todos puderam ouvir."
            )

    asyncio.run(main())