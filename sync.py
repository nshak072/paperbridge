import time

import requests

from config import collection_mappings, sync_interval
from logger import logger
from zotero_api import sync_collection


def sync_all(dry_run=True):

    for collection_key, destination_directory in collection_mappings.items():
        try:
            sync_collection(collection_key, destination_directory, dry_run=dry_run)

        except requests.exceptions.ConnectionError:
            logger.warning("Zotero is unavailable. Retrying next cycle.")
            return

        except requests.exceptions.RequestException as error:
            logger.error(f"Zotero API error: {error}")

        except OSError as error:
            logger.error(f"Filesystem error: {error}")


def run_sync():

    logger.info("PaperBridge started.")
    logger.info(f"Monitoring {len(collection_mappings)} collections.")
    logger.info(f"Sync interval: {sync_interval} seconds.")

    try:
        while True:
            logger.info("Checking Zotero...")

            sync_all(dry_run=False)

            time.sleep(sync_interval)

    except KeyboardInterrupt:
        logger.info("PaperBridge stopped.")


if __name__ == "__main__":
    run_sync()
