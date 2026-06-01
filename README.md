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

## Melhorias aplicadas nesta versão

- Removido token hardcoded do código.
- Adicionado carregamento seguro por variável de ambiente `DISCORD_TOKEN`.
- Removida a pasta `.idea` do pacote final.
- Corrigido `requirements.txt`, que estava salvo em encoding inadequado.
- Separada a regra de dados em `dice.py`, permitindo testes sem depender do Discord.
- Corrigido erro de chave de tradução em `/explode`.
- Adicionada validação para expressões inválidas, quantidade máxima de dados e lados máximos.
- Adicionado limite de explosões para evitar loop infinito em dados explosivos.
- Corrigido tratamento de erro quando DM está bloqueada no comando `/secret`.
- Adicionado histórico com limite para evitar mensagens gigantes.
- Adicionado `.gitignore`, `.env.example`, testes e documentação de setup.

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

> Importante: o token antigo estava exposto no projeto original. Gere um novo token no painel do Discord antes de publicar o repositório.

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

## Segurança antes de subir no GitHub

Antes de publicar:

1. Gere um novo token para o bot no Discord Developer Portal.
2. Nunca envie `.env` para o repositório.
3. Verifique se o repositório não contém `.idea`, `__pycache__`, `.venv` ou arquivos temporários.
4. Use o `.env.example` apenas como modelo público.