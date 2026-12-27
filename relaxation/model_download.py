"""Retry interrupted public model downloads without changing model or revision."""
import os,time,json
import requests


def load_model(operation,pause=None):
    pause=pause or time.sleep
    for attempt in range(4):
        try:return operation()
        except Exception as error:
            current=error;retry=False;seen=set();rate_limited=False;retry_after=0
            while current is not None and id(current) not in seen:
                seen.add(id(current))
                response=getattr(current,'response',None)
                status=getattr(response,'status_code',None)
                if status==429:
                    rate_limited=True
                    try:retry_after=max(retry_after,float(response.headers.get('Retry-After',0)))
                    except (AttributeError,TypeError,ValueError):pass
                if status in (401,403,404):raise error
                retry=retry or status in (408,429,500,502,503,504) or isinstance(current,(TimeoutError,ConnectionError,requests.exceptions.Timeout,requests.exceptions.ConnectionError))
                retry=retry or (type(current).__name__=='LocalEntryNotFoundError' and os.getenv('HF_HUB_OFFLINE','0')!='1')
                current=current.__cause__ or current.__context__
            if not retry or attempt==3:raise
            print(json.dumps({'check':'public_model_download_retry','attempt':attempt+1,'error_type':type(error).__name__}),flush=True)
            pause(min(300,max(30*2**attempt,retry_after))+(os.getpid()%13) if rate_limited else 2**attempt)
