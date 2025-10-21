import discord
from discord.ext import commands
import datetime

#================ WHITELIST ===============
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)

MOD_LOG_CHANNEL_ID = 1418038679758438574  # قم بتعديلها لقناة اللوق في سيرفرك
WHITELIST_IDS = [
    651095740390834176,  # probot
    282859044593598464,  # shigel
    1054760518830800947,  # security
    1163851870431883287,
]


@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="!help"))
    print(f"Protection bot is running as {bot.user} ({bot.user.id})")

def is_whitelisted(user_id: int) -> bool:
    return user_id in WHITELIST_IDS or user_id == bot.user.id

async def send_mod_log(guild: discord.Guild, text: str):
    ch = guild.get_channel(MOD_LOG_CHANNEL_ID)
    if ch:
        try:
            await ch.send(text)
        except Exception:
            print("Could not send mod log.")

#================ ANTI BAN ===============
@bot.event
async def on_member_ban(guild: discord.Guild, user: discord.User):
    try:
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.ban):
            # إذا الهدف هو نفس المستخدم ومَن الفاعل ليس البوت نفسه
            if entry.target.id == user.id and entry.user and entry.user.id != bot.user.id:
                actor_id = entry.user.id
                if not is_whitelisted(actor_id):
                    # فك الحظر عن المستخدم
                    try:
                        await guild.unban(user, reason="Anti-Ban: unauthorized ban")
                    except Exception:
                        pass
                    # محاولة حظر الفاعل
                    try:
                        await guild.ban(entry.user, reason="Anti-Ban: banning untrusted user")
                    except Exception:
                        pass
                    await send_mod_log(guild, f"{entry.user} attempted to ban {user} and was banned automatically (Anti-Ban).")
    except Exception as e:
        print("on_member_ban error:", e)

#================ ANTI KICK ===============
@bot.event
async def on_member_remove(member: discord.Member):
    guild = member.guild
    try:
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.kick):
            if entry.target.id == member.id and entry.user and entry.user.id != bot.user.id:
                actor_id = entry.user.id
                if not is_whitelisted(actor_id):
                    # محاولة حظر الفاعل الذي قام بالطرد
                    try:
                        await guild.ban(entry.user, reason="Anti-Kick: banning untrusted user")
                    except Exception:
                        pass
                    await send_mod_log(guild, f"{member} was kicked by {entry.user}, who was banned automatically (Anti-Kick).")
    except Exception as e:
        print("on_member_remove error:", e)

#================ ANTI CHANNEL DELETE ===============
@bot.event
async def on_guild_channel_delete(channel: discord.abc.GuildChannel):
    guild = channel.guild
    try:
        async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
            if entry.user and entry.user.id != bot.user.id:
                actor_id = entry.user.id
                if not is_whitelisted(actor_id):
                    # عقاب الفاعل بمحاولة حظره
                    try:
                        await guild.ban(entry.user, reason="Anti-DeleteChannel: banning untrusted user")
                    except Exception:
                        pass
                    # محاولة إعادة إنشاء القناة المحذوفة (نصية أو صوتية أو كاتيجوري)
                    try:
                        if isinstance(channel, discord.TextChannel):
                            new_ch = await guild.create_text_channel(
                                name=channel.name,
                                category=channel.category,
                                overwrites=channel.overwrites,
                                topic=getattr(channel, "topic", None),
                                nsfw=getattr(channel, "nsfw", False),
                                reason="Anti-DeleteChannel: restoring text channel"
                            )
                        elif isinstance(channel, discord.VoiceChannel):
                            new_ch = await guild.create_voice_channel(
                                name=channel.name,
                                category=channel.category,
                                overwrites=channel.overwrites,
                                bitrate=getattr(channel, "bitrate", None),
                                user_limit=getattr(channel, "user_limit", 0),
                                reason="Anti-DeleteChannel: restoring voice channel"
                            )
                        elif isinstance(channel, discord.CategoryChannel):
                            new_ch = await guild.create_category(
                                name=channel.name,
                                overwrites=channel.overwrites,
                                reason="Anti-DeleteChannel: restoring category"
                            )
                        else:
                            new_ch = None
                    except Exception as e:
                        new_ch = None
                        print(f"Error recreating channel: {e}")

                    await send_mod_log(guild, f"Channel '{channel.name}' was deleted by {entry.user} (not whitelisted). They were banned and the channel was restored.")
    except Exception as e:
        print("on_guild_channel_delete error:", e)

#================ HELP ===============
@bot.command(name="help")
async def help_cmd(ctx):
    # محتوى المساعدة — سهل التعديل
    help_content = {
        "<:ta:1429852687398076498> Voice": [
            "<:xone:1429851316263456978> !join",
            "<:xone:1429851316263456978> !leave",
        ],
        "<:ta:1429852687398076498> General": [
            "<:xone:1429851316263456978> !ping",
            "<:xone:1429851316263456978> !avatar",
            "<:xone:1429851316263456978> !stats"
        ],
        "<:ta:1429852687398076498> Admin": [
            "<:xone:1429851316263456978> !say <text>",
            "<:xone:1429851316263456978> !clear <amount>",
            "<:xone:1429851316263456978> !kick <member>",
            "<:xone:1429851316263456978> !ban <member>",
            "<:xone:1429851316263456978> !dm <member> <message>",
            "<:xone:1429851316263456978> !mutevoice <member>",
            "<:xone:1429851316263456978> !unmutevoice <member>"
        ]
    }

    # إنشاء الـ embed
    embed = discord.Embed(
        title="<:exo_staff_black:1429854062421213286> Nexoria System — Help <:exo_staff_black:1429854062421213286>",
        description="Bot commands:<:dev:1429854302733860986>",
        color=discord.Color.default(),
        timestamp=datetime.datetime.utcnow()
    )

    # إضافة الأوامر للـ embed
    for category, commands_list in help_content.items():
        embed.add_field(
            name=category,
            value="\n".join(commands_list),
            inline=False
        )

    # إضافة صورة البوت في الجانب (thumbnail)
    embed.set_thumbnail(url=bot.user.avatar.url)

    await ctx.send(embed=embed)

#================ JOIN ===============
@bot.command()
async def join(ctx):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send("Join a voice channel first <:ta:1429852687398076498>.")
        return
    channel = ctx.author.voice.channel
    if ctx.voice_client is None:
        await channel.connect()
    else:
        await ctx.voice_client.move_to(channel)
    await ctx.send(f"Joined {channel.name}")

#================ LEAVE ===============
@bot.command()
async def leave(ctx):
    vc = ctx.voice_client
    if vc:
        await vc.disconnect()
        await ctx.send("Left the voice channel <:ta:1429852687398076498>.")
    else:
        await ctx.send("Bot is not in a voice channel.")

#================ PING ===============
@bot.command()
async def ping(ctx):
    await ctx.send(f"Pong: {round(bot.latency * 1000)}ms <:pingbom:1429890078267670580>")

#================ AVATAR ===============
@bot.command()
async def avatar(ctx, member: discord.Member = None):
    member = member or ctx.author
    embed = discord.Embed(title=f"{member.display_name}'s Avatar", color=discord.Color.default(), timestamp=datetime.datetime.utcnow())
    embed.set_image(url=member.display_avatar.url)
    embed.set_footer(text=f"Requested by {ctx.author}", icon_url=ctx.author.display_avatar.url)
    await ctx.send(embed=embed)

#================ STATS ===============
import datetime
import discord
from discord.ext import commands

#================ STATS ===============
#================ STATS =============== 
@bot.command(name="stats")
async def stats(ctx):
    g = ctx.guild

    # حذف رسالة المستخدم
    await ctx.message.delete()

    # حساب عدد الموجودين في الرومات الصوتية
    voice_members = sum(1 for member in g.members if member.voice and member.voice.channel)

    # عدد الـ boosts
    boosts = g.premium_subscription_count

    # إنشاء الـ embed
    embed = discord.Embed(
        title=g.name,
        color=discord.Color.default(),
        timestamp=datetime.datetime.utcnow()
    )

    # إضافة صورة السيرفر كـ thumbnail
    if g.icon:
        embed.set_thumbnail(url=g.icon.url)

    embed.add_field(name="<:person91:1429851095403986954> Members:", value=f"⟿ {g.member_count}", inline=True)
    embed.add_field(name="<:voice_channel62:1429851140161540136> Voice:", value=f"⟿ {voice_members}", inline=True)
    embed.add_field(name="<:BoosterN:1429864122425802792> Boosts:", value=f"⟿ {boosts}", inline=True)

    # إرسال الرسالة وتخزينها
    bot_message = await ctx.send(embed=embed)

    # إضافة reaction على رسالة البوت
    await bot_message.add_reaction("<:ta:1429852687398076498>")




#================ SAY ===============
@bot.command()
@commands.has_permissions(manage_messages=True)
async def say(ctx, *, text: str = None):
    try:
        await ctx.message.delete()
    except Exception as e:
        print(f"Failed to delete the command message: {e}")

    files = []
    source_message = None  # الرسالة التي تحتوي على الصورة الأصلية

    # Check for attachments in the same command message
    if ctx.message.attachments:
        source_message = ctx.message
        for attachment in ctx.message.attachments:
            try:
                file = await attachment.to_file()
                files.append(file)
            except Exception as e:
                print(f"Failed to process attachment: {e}")
    else:
        # No attachments in command message → search for last attachment in the channel
        async for msg in ctx.channel.history(limit=20):
            if msg.attachments and msg.id != ctx.message.id:
                source_message = msg
                for attachment in msg.attachments:
                    try:
                        file = await attachment.to_file()
                        files.append(file)
                    except Exception as e:
                        print(f"Failed to fetch attachment from previous message: {e}")
                if files:
                    break

    if not text and not files:
        await ctx.send("You must provide a message or attach a file.")
        return

    try:
        await ctx.send(content=text, files=files)
    except Exception as e:
        await ctx.send(f"An error occurred while sending the message: {e}")
        return

    # Delete the original message that had the attachment (if it's not the same as ctx.message)
    if source_message and source_message.id != ctx.message.id:
        try:
            await source_message.delete()
        except Exception as e:
            print(f"Failed to delete original attachment message: {e}")


#================ CLEAR ===============
@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int):
    if amount <= 0:
        await ctx.send("Amount must be greater than zero.")
        return
    await ctx.channel.purge(limit=amount)
    await ctx.send(f"Cleared {amount} messages <:ta:1429852687398076498>.", delete_after=5)

#================ KICK ===============
@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason: str = None):
    try:
        await member.kick(reason=reason)
        await ctx.send(f"{member} has been kicked <:ta:1429852687398076498>.")
    except Exception as e:
        await ctx.send("Could not kick the member. Ensure bot has appropriate permissions.")
        print("kick error:", e)

#================ BAN ===============
@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason: str = None):
    try:
        await member.ban(reason=reason)
        await ctx.send(f"{member} has been banned <:ta:1429852687398076498>.")
    except Exception as e:
        await ctx.send("Could not ban the member. Ensure bot has appropriate permissions.")
        print("ban error:", e)

#================ DM ===============
@bot.command()
@commands.has_permissions(manage_messages=True)
async def dm(ctx, member: discord.Member, *, message: str):
    try:
        await member.send(message)
        await ctx.send(f"Message sent to {member.display_name} <:ta:1429852687398076498>.")
        await ctx.message.delete()  # حذف رسالة المستخدم بعد إرسال الرسالة
    except discord.Forbidden:
        await ctx.send("Cannot send DM to this user.")
    except Exception as e:
        await ctx.send("Failed to send DM.")
        print("dm error:", e)

#================ MUTEVOICE ===============
@bot.command()
@commands.has_permissions(manage_roles=True)
async def mutevoice(ctx, member: discord.Member):
    if member.voice and member.voice.channel:
        try:
            await member.edit(mute=True)
            await ctx.send(f"{member} has been voice muted <:ta:1429852687398076498>")
        except Exception as e:
            await ctx.send("Could not mute the member. Ensure bot has appropriate permissions and role position.")
            print("mutevoice error:", e)
    else:
        await ctx.send("Member is not in a voice channel.")

#================ UNMUTEVOICE ===============
@bot.command()
@commands.has_permissions(manage_roles=True)
async def unmutevoice(ctx, member: discord.Member):
    if member.voice and member.voice.channel:
        try:
            await member.edit(mute=False)
            await ctx.send(f"{member} has been unmuted <:ta:1429852687398076498>")
        except Exception as e:
            await ctx.send("Could not unmute the member. Ensure bot has appropriate permissions and role position.")
            print("unmutevoice error:", e)
    else:
        await ctx.send("Member is not in a voice channel.")

#================ TOKEN ===============
bot.run("")
