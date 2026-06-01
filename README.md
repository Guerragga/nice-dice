# Nice Dice 🎲

Bot de Discord para rolagem de dados em RPGs, com comandos slash, suporte a múltiplos idiomas, rolagens secretas, vantagem/desvantagem, dados explosivos, histórico e modo de acessibilidade com TTS.

## Principais comandos

| Comando | Exemplo | Função |
|---|---:|---|
| `/roll` | `1d20+5` | Rola dados com modificadores positivos ou negativos. |
| `/adv` | `d20` | Rola 1 dado com vantagem e usa o maior resultado. |
| `/dis` | `d20` | Rola 1 dado com desvantagem e usa o menor resultado. |
| `/secret` | `1d20+3` | Envia a rolagem por DM. |
| `/explode` | `2d6` | Rola dados explosivos, repetindo quando cai o valor máximo. |
| `/history` | — | Mostra suas últimas rolagens. |
| `/access` | — | Liga/desliga TTS nas rolagens. |
| `/setlanguage` | `pt_br` | Define o idioma do usuário. |
| `/info` | — | Lista os comandos disponíveis. |

## Como rodar localmente

### 1. Criar ambiente virtual

No Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

No Windows CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

No Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar o token

Copie o arquivo `.env.example` para `.env`:

```bash
cp .env.example .env
```

No Windows, pode fazer manualmente pelo Explorer ou usar:

```cmd
copy .env.example .env
```

Depois edite o `.env`:

```env
DISCORD_TOKEN=seu_token_real_aqui
DEFAULT_LANGUAGE=pt_br
```

### 4. Rodar o bot

```bash
python main.py
```

## Como rodar os testes

```bash
python -m unittest discover
```

## Estrutura

```text
.
├── dice.py              # Regras puras de rolagem de dados
├── main.py              # Bot Discord e comandos slash
├── languages/           # Arquivos de tradução
├── tests/               # Testes automatizados básicos
├── .env.example         # Exemplo de configuração local
├── .gitignore
├── requirements.txt
└── README.md
```