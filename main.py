import sys

import docker

import configInit
import rclone_service
import util

"""
To create an executable file run this command (in the same folder where main.py is located) to build it:
-- The executable file will be created in the `dist` folder. 

docker run --rm   -v $(pwd):/build   -w /build   debian:stable   bash -c "apt update && \
           apt install -y python3 python3-pip python3-venv binutils && \
           python3 -m venv venv && \
           venv/bin/pip install --upgrade pip && \
           venv/bin/pip install -r requirements.txt && \
           venv/bin/pip install pyinstaller && \
           venv/bin/pyinstaller --onefile main.py"
"""


def startMainProcess(config, client):
    util.notifyUser(4967467, config, True, ":checkered_flag: Starting scheduled rclone process")

    ## call Wake-On-LAN if it was setup
    util.call_WOL(config, client)

    ## start all stopped services!!
    rclone_service.start_rclone(config)

    util.notifyUser(4967467, config, True, "Backing up finished successfully!",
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
