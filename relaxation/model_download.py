"""Retry interrupted public model downloads without changing model or revision."""
import os,time,json
import requests


def load_model(operation,pause=None):
    pause=pause or time.sleep
    for attempt in range(3):
        try:return operation()
        except Exception as error:
            current=error;retry=False;seen=set()
            while current is not None and id(current) not in seen:
                seen.add(id(current))
                status=getattr(getattr(current,'response',None),'status_code',None)
                if status in (401,403,404):raise error
                retry=retry or status in (408,429,500,502,503,504) or isinstance(current,(TimeoutError,ConnectionError,requests.exceptions.Timeout,requests.exceptions.ConnectionError))
                retry=retry or (type(current).__name__=='LocalEntryNotFoundError' and os.getenv('HF_HUB_OFFLINE','0')!='1')
                current=current.__cause__ or current.__context__
            if not retry or attempt==2:raise
            print(json.dumps({'check':'public_model_download_retry','attempt':attempt+1,'error_type':type(error).__name__}),flush=True)
            pause(2**attempt)
