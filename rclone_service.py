import subprocess
import glob

import re
from datetime import datetime
from pathlib import Path
from typing import List

from configInit import FoldersToBackup
import util
import sys

SIZE_UNITS = {"B": 1, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3, "TiB": 1024 ** 4, "PiB": 1024 ** 5}


def get_transferred_bytes(cur_timestamp):
    """Sum the transferred size from the last rclone stats block of each log of this run."""
    total = 0
    for log_file in glob.glob(f"logs/*_{cur_timestamp}.log"):
        last_match = None
        try:
            with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
                for line in f:
                    # size line only, e.g. "Transferred:   22.216 GiB / 22.216 GiB, 100%, ..."
                    match = re.match(r'Transferred:\s+([\d.]+) ([KMGTP]iB|B) / ', line)
                    if match:
                        last_match = match
        except OSError as e:
            print(f"WARN: Could not read transfer stats from {log_file}: {e}")
        if last_match:
            total += float(last_match.group(1)) * SIZE_UNITS[last_match.group(2)]
    return total


def format_size(num_bytes):
    return f"{num_bytes / 1000 ** 3:.2f} GB"


def format_duration(seconds):
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m {secs}s" if hours else f"{minutes}m {secs}s"


def check_logs_and_report(config, cur_timestamp):
    """Read latest logs for each folder and report if any errors found. Returns True if there were any."""
    print("Checking backup logs...")

    # Find all logs with current timestamp
    log_pattern = f"logs/*_{cur_timestamp}.log"
    log_files = glob.glob(log_pattern)

    if not log_files:
        util.notifyUser(15475228, config, True, "❌CRITICAL❌","No log files found! Now Exiting!")
        sys.exit(0)

    err_title_str = []
    err_desc_str = []
    for log_file in log_files:
        src_folder_name = Path(log_file).stem.split('_')[0]  # Extract source folder name
        print(f"Checking log: {src_folder_name}")

        try:
            with open(log_file, 'r') as f:
                content = f.read()
                if re.search(r'ERROR|FAILED|CRITICAL', content):
                    err_title_str.append(f"WARN: Errors found when backing up")
                    err_desc_str.append(f"folder: `{src_folder_name}`\n logfile: `{log_file}`")

        except Exception as e:
            err_title_str.append(f"❌ERROR❌: Could not read logfile: {log_file}")

    if err_title_str:
        desc = "- " + '\n- '.join([item for item in err_desc_str])
        util.notifyUser(15128838, config, True, err_title_str[0], desc)

    return bool(err_title_str)



def start_rclone(config):
    cur_timestamp = datetime.now().strftime("%Y-%m-%d_%H_%M_%S")

    parallel_folders: List[List[FoldersToBackup]] = []
    sequential_folders: List[FoldersToBackup] = []
    for lis in config.folders_bckp:
        if len(lis) > 1:
            parallel_folders.append(lis)
        else:
            sequential_folders.append(lis[0])

    # run the parallel first:
    for grp in parallel_folders:
        all_src_folders = "- " + '\n- '.join(["`" + item.source_directory + "`" for item in grp])
        util.notifyUser(868684, config, True, f"Now running in parallel backup for the following folders", all_src_folders)
        processes = []
        for elem in grp:
            process = subprocess.Popen(
                ["rclone", "sync", elem.source_directory, f"{elem.name_of_service}:{elem.target_directory}",
                 f"--log-file=logs/{Path(elem.source_directory).name}_{cur_timestamp}.log", "--log-level=DEBUG", "--checksum", "--low-level-retries=5"])
            processes.append(process)
        for p in processes:
            p.wait()

        # Check parallel results
        # failed = any(p.returncode != 0 for p in processes)
        # if failed:
        #     util.notifyUser(15475228, config, True, "❌CRITICAL❌","Parallel backup failed! Now Exiting!")
        #     sys.exit(0)

    # run the sequential:
    for elem in sequential_folders:
        util.notifyUser(868684, config, True, f"Now running sequential backup for the following folder", "`" + elem.source_directory + "`" )
        result = subprocess.run(
            ["rclone", "sync", elem.source_directory, f"{elem.name_of_service}:{elem.target_directory}",
             f"--log-file=logs/{Path(elem.source_directory).name}_{cur_timestamp}.log",
             "--log-level=DEBUG", "--checksum", "--low-level-retries=5"])

        # if result.returncode != 0:
        #     util.notifyUser(15475228, config, True,
        #                     f"❌CRITICAL❌",f"Sequential backup failed for {elem.source_directory}! Now Exiting!")
        #     sys.exit(0)

    has_errors = check_logs_and_report(config, cur_timestamp)
    return get_transferred_bytes(cur_timestamp), has_errors
