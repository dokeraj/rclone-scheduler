import time
from discord_webhook import DiscordWebhook, DiscordEmbed
import re

def safeCast(val, to_type, default=None):
    try:
        return to_type(val)
    except (ValueError, TypeError):
        return default


def safeCastBool(val, default=False):
    try:
        return str(val).lower() in ['true', '1', 'y', 'yes']
    except Exception as e:
        return default


def isTimeFormat(inputTime):
    try:
        time.strptime(inputTime, '%H:%M')
        return True
    except Exception as e:
        return False


def is_valid_mac_address(mac: str) -> bool:
    if not isinstance(mac, str):
        return False

    mac = mac.strip()

    patterns = [
        r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$',   # Colon separated
        r'^([0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2}$',   # Hyphen separated
        r'^[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}$'  # Cisco style
    ]

    return any(re.match(pattern, mac) for pattern in patterns)

def notifyUser(color, config, notifyDiscord, titleMsg=None, descMsg=None):
    emoji = [":checkered_flag:", ":books:", ":wink:", "*"]
    titleMsgCmd = titleMsg
    descMsgCmd = descMsg

    if titleMsg is not None and descMsg is None:
        for e in emoji:
            titleMsgCmd = titleMsgCmd.replace(e, "").strip()
        print(titleMsgCmd)
    elif titleMsg is None and descMsg is not None:
        for e in emoji:
            descMsgCmd = descMsgCmd.replace(e, "").strip()
        print(descMsgCmd)
    elif titleMsg is not None and descMsg is not None:
        for e in emoji:
            titleMsgCmd = titleMsgCmd.replace(e, "").strip()
            descMsgCmd = descMsgCmd.replace(e, "").strip()
        print(f"{titleMsgCmd}. {descMsgCmd}")

    if notifyDiscord:
        webhook = DiscordWebhook(url=config.discordWebhook)

        embedColor = color
        if titleMsg is not None and descMsg is None:
            embed = DiscordEmbed(title=titleMsg, color=embedColor)
        elif titleMsg is None and descMsg is not None:
            embed = DiscordEmbed(description=descMsg, color=embedColor)
        elif titleMsg is not None and descMsg is not None:
            embed = DiscordEmbed(title=titleMsg, description=descMsg, color=embedColor)

        webhook.add_embed(embed)

        try:
            webhook.execute()
        except Exception as e:
            print("ERROR: discord Url is not valid - you will still be getting info in the container logs!")


def call_WOL(config, dockerClient):
    if config.wakeOnLan.image is not None and config.wakeOnLan.mac_address is not None:
        wolMsgTitle = f"\nNow waking up PC on mac address: {config.wakeOnLan.mac_address}, so it can receive the rclone push.."
        wolMsgDesc = f":clock: Waiting for {config.wakeOnLan.timeout} seconds before running RClone command.."
        WOLEnvVars = {"MAC": config.wakeOnLan.mac_address}

        dockerClient.containers.run(config.wakeOnLan.image, network_mode="host",
                                    name="WOL-rclone-scheduler", remove=True,
                                    environment=WOLEnvVars)
        notifyUser(868684, config, True, wolMsgTitle, wolMsgDesc)
        time.sleep(config.wakeOnLan.timeout)
