import os
import sys
from dataclasses import dataclass
from os import path
from pathlib import Path
from typing import Optional

import util
import yaml


@dataclass
class FoldersToBackup:
    source_directory: str
    name_of_service: str
    target_directory: str


@dataclass
class WakeOnLanConfig:
    mac_address: Optional[str]
    timeout: int
    image: str


@dataclass
class Config:
    folders_bckp: list[list[FoldersToBackup]]
    discordWebhook: Optional[str]
    wakeOnLan: Optional[WakeOnLanConfig]


# can be found here: https://hub.docker.com/r/r0gger/docker-wake-on-lan/tags
# hidden env var to set the image of the wake on lan docker image
WOL_R0GGER_IMAGE = os.getenv("WOL_R0GGER_IMAGE", "r0gger/docker-wake-on-lan:latest")

conf = Config([], None, None)


def checkMandatoryFields():
    if conf.wakeOnLan is None:
        print("WARN: Wake-on-LAN is not setup - This is not mandatory but recommended based on your setup.")

    if len(conf.folders_bckp) < 1:
        print(f"""ERROR: Must specify at least one folder to backup! Now Exiting!""")
        sys.exit(0)

    if conf.discordWebhook is None:
        print("WARN: Discord webhook has not been set! Discord notifications are not mandatory but highly recommended!")


def printSetConfig():
    resultStr = "The following config params were set:\n"

    if conf.wakeOnLan is not None:
        resultStr += f"Wake on LAN:\n"
        resultStr += f"\t- mac_address = {conf.wakeOnLan.mac_address}\n"
        resultStr += f"\t- timeout = {conf.wakeOnLan.timeout}\n"

    resultStr += f"folders_bckp:\n"
    for idx, listi in enumerate(conf.folders_bckp):
        if len(listi) > 1:
            resultStr += f"- Group of directories No.{idx} that will run simultaneously: \n"
        else:
            resultStr += f"- The following directory No.{idx} that will run sequentially: \n"
        for id, li in enumerate(listi):
            resultStr += f"\t- source_directory = {li.source_directory}\n"
            resultStr += f"\t- name_of_service = {li.name_of_service}\n"
            resultStr += f"\t- target_directory = {li.target_directory}\n"
            if len(listi) > 1 and id != len(listi) - 1:
                resultStr += f"\tAND\n"
            else:
                resultStr += f"\t\n"

    resultStr += f"- discord_webhooks = {conf.discordWebhook}\n"

    print(resultStr)


def initConfig():
    try:
        if path.exists('yaml/config.yml'):
            with open('yaml/config.yml') as f:
                docs = yaml.load_all(f, Loader=yaml.FullLoader)

                for doc in docs:
                    for k, v in doc.items():
                        if k == "general_settings" and v is not None:
                            for generalKey, generalVal in v.items():

                                # WOL
                                if generalKey == "WOL":
                                    wolConf = WakeOnLanConfig(None, None, None)
                                    for wolKey, wolVal in generalVal.items():
                                        if wolKey == "mac_address":
                                            if util.is_valid_mac_address(wolVal) and wolVal != "<MAC_ADDRESS>":
                                                wolConf.mac_address = wolVal
                                            else:
                                                print(
                                                    "ERROR: WOL mac address is not valid or not set at all. Now exiting!")
                                                sys.exit(0)

                                        if wolKey == "sleep_timeout_secs" and wolVal is not None:
                                            wolConf.timeout = util.safeCast(wolVal, int, 20)

                                    wolConf.image = WOL_R0GGER_IMAGE
                                    conf.wakeOnLan = wolConf

                        # -------------------
                        # FOLDERS TO BACKUP
                        # -------------------
                        if k == "folders_to_backup" and v is not None:
                            all_groups = []

                            for group_name, folder_list in v.items():
                                group = []

                                for folder in folder_list:
                                    source = folder.get("source_directory")
                                    service = folder.get("name_of_service")
                                    target = folder.get("target_directory")

                                    if not source or not Path(source).is_dir():
                                        print(f"ERROR: Invalid source_directory: {source}")
                                        sys.exit(0)

                                    if not service:
                                        print("ERROR: name_of_service must be set!")
                                        sys.exit(0)

                                    group.append(
                                        FoldersToBackup(
                                            source_directory=source,
                                            name_of_service=service,
                                            target_directory=target
                                        )
                                    )

                                all_groups.append(group)

                            conf.folders_bckp = all_groups

                        # -------------------
                        # DISCORD WEBHOOK
                        # -------------------
                        if k == "discord_webhook":
                            if v and v != "<PASTE YOUR DISCORD WEBHOOK HERE>":
                                conf.discordWebhook = v

            checkMandatoryFields()
            printSetConfig()
            return conf

        else:
            print(
                "ERROR: config.yml file not found (please bind the volume that contains the config.yml file) - now exiting!")
            sys.exit(0)

    except Exception as e:
        print("ERROR: config.yml file is not a valid yml file - now exiting!", e)
        sys.exit(0)
