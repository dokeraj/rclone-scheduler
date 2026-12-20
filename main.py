import docker
import schedule
import time
import configInit
import calendar
from datetime import datetime
import rclone_service
import sys
import util
from os import path
from pathlib import Path


def startMainProcess(config, client):
    start_time = time.monotonic()
    util.notifyUser(4967467, config, True, ":checkered_flag: Starting scheduled rclone process")

    ## call Wake-On-LAN if it was setup
    util.call_WOL(config, client)

    ## start all stopped services!!
    transferred_bytes, has_errors = rclone_service.start_rclone(config)
    total_time = rclone_service.format_duration(time.monotonic() - start_time)
    total_size = rclone_service.format_size(transferred_bytes)

    if has_errors:
        color, title = 15128838, "Backup finished with errors!"
    else:
        color, title = 4967467, "Backing up finished successfully!"

    util.notifyUser(color, config, True, title,
                    f"Total time: **{total_time}**\n"
                    f"Transferred: **{total_size}**\n\n"
                    "See you at the next scheduled time :wink:")


if __name__ == '__main__':
    print("STARTING SCRIPT!")

    try:
        client = docker.DockerClient(base_url='unix://var/run/docker.sock')
    except Exception as e:
        print("ERROR: cannot find docker server! now exiting!")
        sys.exit(0)

    # Check if yaml/config.yml file exists
    config = configInit.initConfig()

    startMainProcess(config, client)

