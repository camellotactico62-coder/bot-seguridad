import discord
from discord.ext import commands
import time
import datetime
import os

TOKEN = os.getenv("TOKEN")

CANAL_LOGS = "logs"
ROL_MOD    = "Moderador"
MAX_MSGS   = 5

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

spam_control = {}
advertencias = {}

PALABRAS_PROHIBIDAS = [
    "negro de mierda", "pinche negro", "indio muerto de hambre",
    "maldito indio", "sudaca", "naco", "prieto",
    "heil hitler", "nazi", "muerte a los judios", "muerte a los negros",
    "blancos superiores", "raza inferior",
    "gore", "snuff", "te voy a matar", "te voy a cortar",
    "muerte a", "voy a matarte",
    "pornografia", "xxx", "onlyfans.com", "porn", "hentai",
    "nsfw", "desnud", "pack de",
]

async def log(guild, mensaje):
    canal = discord.utils.get(guild.text_channels, name=CANAL_LOGS)
    if canal:
        embed = discord.Embed(description=mensaje, color=discord.Color.red())
        await canal.send(embed=embed)

async def advertir(member, guild, razon):
    user_id = member.id
    if user_id not in advertencias:
        advertencias[user_id] = 0
    advertencias[user_id] += 1
    num = advertencias[user_id]

    await log(guild, f"⚠️ **Advertencia {num}/3** | {member} | Razón: {razon}")

    try:
        await member.send(f"⚠️ Tienes **{num}/3 advertencias** en el servidor.\nRazón: {razon}")
    except:
        pass

    if num == 2:
        await member.timeout(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=10))
        await log(guild, f"🔇 {member} silenciado 10 minutos por acumular 2 advertencias.")
    elif num >= 3:
        await member.ban(reason="3 advertencias acumuladas")
        await log(guild, f"🔨 {member} baneado por acumular 3 advertencias.")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    rol_mod = discord.utils.get(message.guild.roles, name=ROL_MOD)
    es_mod = rol_mod in message.author.roles

    contenido = message.content.lower()

    for palabra in PALABRAS_PROHIBIDAS:
        if palabra in contenido:
            await message.delete()
            await message.channel.send(
                f"{message.author.mention} ⚠️ Mensaje eliminado por contenido prohibido.",
                delete_after=5
            )
            await advertir(message.author, message.guild, f"Uso de palabra prohibida: `{palabra}`")
            return

    if ("http://" in contenido or "https://" in contenido) and not es_mod:
        await message.delete()
        await message.channel.send(
            f"{message.author.mention} ❌ No se permiten links.",
            delete_after=5
        )
        await advertir(message.author, message.guild, "Envío de link no permitido")
        return

    user_id = message.author.id
    ahora = time.time()

    if user_id not in spam_control:
        spam_control[user_id] = []

    spam_control[user_id] = [t for t in spam_control[user_id] if ahora - t < 5]
    spam_control[user_id].append(ahora)

    if len(spam_control[user_id]) >= MAX_MSGS:
        await message.author.timeout(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5))
        await message.channel.send(
            f"{message.author.mention} 🚫 Spam detectado. Silenciado 5 minutos.",
            delete_after=5
        )
        await log(message.guild, f"🚫 **Spam** | {message.author} silenciado 5 minutos.")
        return

    await bot.process_commands(message)

entradas_recientes = []

@bot.event
async def on_member_join(member):
    ahora = time.time()
    entradas_recientes.append(ahora)
    entradas_recientes[:] = [t for t in entradas_recientes if ahora - t < 10]

    if len(entradas_recientes) >= 5:
        await member.kick(reason="Anti-raid activado")
        await log(member.guild, f"🛡️ **Anti-raid** | {member} expulsado automáticamente.")

@bot.event
async def on_member_ban(guild, user):
    await log(guild, f"🔨 **Ban** | {user} fue baneado.")

@bot.event
async def on_member_remove(member):
    await log(member.guild, f"👢 **Salida** | {member} salió del servidor.")

@bot.command()
@commands.has_role(ROL_MOD)
async def ban(ctx, member: discord.Member, *, razon="Sin razón"):
    await member.ban(reason=razon)
    await ctx.send(f"🔨 {member} baneado. Razón: {razon}")
    await log(ctx.guild, f"🔨 **Ban** | {member} baneado por {ctx.author}. Razón: {razon}")

@bot.command()
@commands.has_role(ROL_MOD)
async def kick(ctx, member: discord.Member, *, razon="Sin razón"):
    await member.kick(reason=razon)
    await ctx.send(f"👢 {member} expulsado. Razón: {razon}")
    await log(ctx.guild, f"👢 **Kick** | {member} expulsado por {ctx.author}. Razón: {razon}")

@bot.command()
@commands.has_role(ROL_MOD)
async def advertencias_ver(ctx, member: discord.Member):
    num = advertencias.get(member.id, 0)
    await ctx.send(f"{member} tiene **{num}/3 advertencias**.")

@bot.command()
@commands.has_role(ROL_MOD)
async def limpiar_advertencias(ctx, member: discord.Member):
    advertencias[member.id] = 0
    await ctx.send(f"✅ Advertencias de {member} limpiadas.")

@bot.event
async def on_ready():
    print(f"Bot de seguridad encendido: {bot.user}")

bot.run(TOKEN)