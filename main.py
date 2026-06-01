"""Nice Dice - Discord bot for RPG dice rolls."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

import discord
from discord import app_commands
from discord.ext import commands

from dice import (
    DiceError,
    RollResult,
    format_roll_result,
    parse_roll_expression,
    roll_exploding,
    roll_with_advantage,
    roll_with_disadvantage,
)


BASE_DIR = Path(__file__).resolve().parent
LANGUAGES_DIR = BASE_DIR / "languages"
ENV_FILE = BASE_DIR / ".env"
HISTORY_LIMIT = 20
DISCORD_MESSAGE_LIMIT = 2000

DEFAULT_TEXT = {
    "access_disabled": "Acessibilidade desativada.",
    "access_enabled": "Acessibilidade ativada. As próximas rolagens usarão TTS.",
    "advantage_result": "Resultado com vantagem",
    "bonus": "Bônus",
    "details": "Detalhes",
    "disadvantage_result": "Resultado com desvantagem",
    "explode_total": "Resultado da rolagem explosiva",
    "history_empty": "Você ainda não tem histórico de rolagens.",
    "history_title": "Seu histórico de rolagens",
    "invalid_language": "Idioma não suportado. Idiomas disponíveis: {languages}",
    "language_set": "Idioma definido para {language}.",
    "result": "Resultado total",
    "roll_error": "Não consegui processar esse comando. {error}",
    "secret_roll": "Rolagem secreta",
    "secret_roll_dm_blocked": "Não consegui enviar DM. Verifique se suas mensagens diretas estão liberadas.",
    "secret_roll_notification": "O resultado foi enviado para suas DMs!",
    "welcome_message": "Olá! Eu sou {bot.user.name}, um bot de rolagem de dados para RPGs. Use /info para ver os comandos.",
}


def load_dotenv(path: Path = ENV_FILE) -> None:
    """Load a simple .env file without requiring extra dependencies."""
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def load_translations(path: Path = LANGUAGES_DIR) -> dict[str, dict[str, str]]:
    translations: dict[str, dict[str, str]] = {}
    if not path.exists():
        return translations

    for file_path in sorted(path.glob("*.json")):
        try:
            with file_path.open("r", encoding="utf-8") as file:
                translations[file_path.stem] = json.load(file)
        except (json.JSONDecodeError, OSError) as exc:
            logging.warning("Could not load language file %s: %s", file_path.name, exc)

    return translations


load_dotenv()
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "pt_br")
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
translations = load_translations()
roll_history: dict[int, list[str]] = {}
user_accessibility: dict[int, bool] = {}
user_languages: dict[int, str] = {}

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="/", intents=intents)
_commands_synced = False


def get_user_language(user_id: int | None) -> str:
    if user_id is None:
        return DEFAULT_LANGUAGE if DEFAULT_LANGUAGE in translations else "en"
    return user_languages.get(user_id, DEFAULT_LANGUAGE if DEFAULT_LANGUAGE in translations else "en")


def text(user_id: int | None, key: str, **kwargs: Any) -> str:
    language = get_user_language(user_id)
    value = translations.get(language, {}).get(key) or DEFAULT_TEXT.get(key) or key
    return value.format(**kwargs) if kwargs else value


def labels_for(user_id: int) -> dict[str, str]:
    return {
        "result": text(user_id, "result").rstrip(":"),
        "details": text(user_id, "details").rstrip(":"),
        "bonus": text(user_id, "bonus"),
    }


def add_history(user_id: int, command: str, result: str) -> None:
    entry = f"/{command}: {result}"
    user_entries = roll_history.setdefault(user_id, [])
    user_entries.append(entry)
    del user_entries[:-HISTORY_LIMIT]


def tts_enabled(user_id: int) -> bool:
    return user_accessibility.get(user_id, False)


def truncate_message(message: str, limit: int = DISCORD_MESSAGE_LIMIT) -> str:
    if len(message) <= limit:
        return message
    return message[: limit - 20] + "\n...mensagem truncada"


async def send_dice_result(interaction: discord.Interaction, command: str, result: RollResult, header_key: str | None = None) -> None:
    user_id = interaction.user.id
    message = format_roll_result(result, labels=labels_for(user_id))
    if header_key:
        header = text(user_id, header_key).rstrip(":")
        message = message.replace(f"**{labels_for(user_id)['result']}:**", f"**{header}:**", 1)

    message = truncate_message(message)
    await interaction.response.send_message(content=message, tts=tts_enabled(user_id))
    add_history(user_id, command, message)


async def send_command_error(interaction: discord.Interaction, error: Exception, example: str) -> None:
    user_id = interaction.user.id
    message = f"{text(user_id, 'roll_error', error=error)}\nExemplo: `{example}`"
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


@bot.event
async def on_ready() -> None:
    global _commands_synced
    if not _commands_synced:
        await bot.tree.sync()
        _commands_synced = True
    logging.info("Bot connected as %s", bot.user)


@bot.event
async def on_guild_join(guild: discord.Guild) -> None:
    welcome_message = text(None, "welcome_message", bot=bot)
    for channel in guild.text_channels:
        if guild.me and channel.permissions_for(guild.me).send_messages:
            await channel.send(welcome_message)
            break


@bot.tree.command(name="setlanguage", description="Set your preferred language.")
@app_commands.describe(language="Language code. Example: pt_br, en, es, fr, jp, ko, ru or zh.")
async def set_language(interaction: discord.Interaction, language: str) -> None:
    language = language.lower().strip()
    if language not in translations:
        await interaction.response.send_message(
            text(interaction.user.id, "invalid_language", languages=", ".join(sorted(translations))),
            ephemeral=True,
        )
        return

    user_languages[interaction.user.id] = language
    await interaction.response.send_message(text(interaction.user.id, "language_set", language=language), ephemeral=True)


@bot.tree.command(name="access", description="Enable or disable accessibility TTS for dice rolls.")
async def access(interaction: discord.Interaction) -> None:
    user_id = interaction.user.id
    if tts_enabled(user_id):
        user_accessibility.pop(user_id, None)
        await interaction.response.send_message(text(user_id, "access_disabled"), ephemeral=True)
    else:
        user_accessibility[user_id] = True
        await interaction.response.send_message(text(user_id, "access_enabled"), ephemeral=True)


@bot.tree.command(name="info", description="Show bot commands and usage examples.")
async def info(interaction: discord.Interaction) -> None:
    await interaction.response.send_message(text(interaction.user.id, "info_message"), ephemeral=True)


@bot.tree.command(name="roll", description="Roll dice. Example: 2d6+3 or 1d20-1.")
@app_commands.describe(expression="Dice expression. Examples: 1d20+5, 2d6+1d4+2, d100")
async def roll(interaction: discord.Interaction, expression: str) -> None:
    try:
        result = parse_roll_expression(expression)
        await send_dice_result(interaction, "roll", result)
    except DiceError as exc:
        await send_command_error(interaction, exc, "/roll expression: 1d20+5")
    except Exception:
        logging.exception("Unexpected error in /roll")
        await send_command_error(interaction, DiceError("erro interno inesperado."), "/roll expression: 1d20+5")


@bot.tree.command(name="adv", description="Roll one die with advantage. Example: d20.")
@app_commands.describe(expression="Single die expression. Example: d20 or 1d20")
async def adv(interaction: discord.Interaction, expression: str) -> None:
    try:
        rolls, total = roll_with_advantage(expression)
        user_id = interaction.user.id
        message = (
            f"**{text(user_id, 'advantage_result').rstrip(':')}:** {total}\n"
            f"**{text(user_id, 'details').rstrip(':')}:** {rolls}"
        )
        await interaction.response.send_message(content=message, tts=tts_enabled(user_id))
        add_history(user_id, "adv", message)
    except DiceError as exc:
        await send_command_error(interaction, exc, "/adv expression: d20")
    except Exception:
        logging.exception("Unexpected error in /adv")
        await send_command_error(interaction, DiceError("erro interno inesperado."), "/adv expression: d20")


@bot.tree.command(name="dis", description="Roll one die with disadvantage. Example: d20.")
@app_commands.describe(expression="Single die expression. Example: d20 or 1d20")
async def dis(interaction: discord.Interaction, expression: str) -> None:
    try:
        rolls, total = roll_with_disadvantage(expression)
        user_id = interaction.user.id
        message = (
            f"**{text(user_id, 'disadvantage_result').rstrip(':')}:** {total}\n"
            f"**{text(user_id, 'details').rstrip(':')}:** {rolls}"
        )
        await interaction.response.send_message(content=message, tts=tts_enabled(user_id))
        add_history(user_id, "dis", message)
    except DiceError as exc:
        await send_command_error(interaction, exc, "/dis expression: d20")
    except Exception:
        logging.exception("Unexpected error in /dis")
        await send_command_error(interaction, DiceError("erro interno inesperado."), "/dis expression: d20")


@bot.tree.command(name="secret", description="Roll dice secretly and receive the result by DM.")
@app_commands.describe(expression="Dice expression. Example: 1d20+5")
async def secret(interaction: discord.Interaction, expression: str) -> None:
    user_id = interaction.user.id
    try:
        result = parse_roll_expression(expression)
        message = format_roll_result(result, labels=labels_for(user_id))
        message = f"**{text(user_id, 'secret_roll').rstrip(':')}**\n{message}"
        await interaction.user.send(truncate_message(message))
        await interaction.response.send_message(text(user_id, "secret_roll_notification"), ephemeral=True)
        add_history(user_id, "secret", message)
    except discord.Forbidden:
        await interaction.response.send_message(text(user_id, "secret_roll_dm_blocked"), ephemeral=True)
    except DiceError as exc:
        await send_command_error(interaction, exc, "/secret expression: 1d20+5")
    except Exception:
        logging.exception("Unexpected error in /secret")
        await send_command_error(interaction, DiceError("erro interno inesperado."), "/secret expression: 1d20+5")


@bot.tree.command(name="explode", description="Roll exploding dice. Example: 2d6.")
@app_commands.describe(expression="Single dice expression. Example: 2d6")
async def explode(interaction: discord.Interaction, expression: str) -> None:
    try:
        result = roll_exploding(expression)
        await send_dice_result(interaction, "explode", result, header_key="explode_total")
    except DiceError as exc:
        await send_command_error(interaction, exc, "/explode expression: 2d6")
    except Exception:
        logging.exception("Unexpected error in /explode")
        await send_command_error(interaction, DiceError("erro interno inesperado."), "/explode expression: 2d6")


@bot.tree.command(name="history", description="View your latest dice rolls.")
async def history(interaction: discord.Interaction) -> None:
    user_id = interaction.user.id
    entries = roll_history.get(user_id, [])
    if not entries:
        await interaction.response.send_message(text(user_id, "history_empty"), ephemeral=True)
        return

    message = f"**{text(user_id, 'history_title')}**\n" + "\n\n".join(entries[-HISTORY_LIMIT:])
    await interaction.response.send_message(truncate_message(message), ephemeral=True)


def main() -> None:
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("DISCORD_TOKEN não foi definido. Crie um .env baseado no .env.example ou configure a variável de ambiente.")
    bot.run(token)


if __name__ == "__main__":
    main()