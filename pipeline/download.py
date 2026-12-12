"""
Download a finished Adaption dataset by its id, in case a script was stopped
while it was waiting (laptop slept, terminal closed...).

    python pipeline/download.py 90ed3918-bd83-487a-9715-e451c1ec7342 data/adaption_invented.csv
"""
import sys

from common import download_rows, get_client, rows_to_labelled, save_extra, wait

if len(sys.argv) != 3:
    sys.exit("usage: python pipeline/download.py <dataset_id> <output csv>")

dataset_id, out = sys.argv[1], sys.argv[2]
client = get_client()
status = wait(client, dataset_id)
if status.status == "succeeded":
    df = rows_to_labelled(download_rows(client, dataset_id, dataset_id[:8]))
    save_extra(df, out)
