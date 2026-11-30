"""Streaming, byte-preserving backups of repeated long-form video."""
import hashlib
import os
from pathlib import Path
import zstandard as zstd

CHUNK=8*1024*1024
# The native libzstd window limit is expressed in bytes, not KiB.
MAX_WINDOW_BYTES=1 << 31

class ArchiveError(RuntimeError):
 def __init__(self,operation):
  self.operation=operation
  super().__init__("Lossless archive operation failed")

def checksum(path):
 with Path(path).open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()

def decoded_checksum(path, destination=None):
 digest=hashlib.sha256();size=0
 with Path(path).open('rb') as source, zstd.ZstdDecompressor(max_window_size=MAX_WINDOW_BYTES).stream_reader(source) as reader:
  while data:=reader.read(CHUNK):
   digest.update(data);size+=len(data)
   if destination is not None:destination.write(data)
 return digest.hexdigest(),size

def pack(source,target):
 source,target=Path(source),Path(target);temporary=target.with_suffix(target.suffix+'.partial')
 expected=checksum(source);size=source.stat().st_size
 try:
  params=zstd.ZstdCompressionParameters.from_level(7,window_log=31,enable_ldm=True,threads=1,write_checksum=1)
  with source.open('rb') as src,temporary.open('wb') as dst:
   zstd.ZstdCompressor(compression_params=params).copy_stream(src,dst,size=size)
  if decoded_checksum(temporary)!=(expected,size):raise ValueError('Lossless backup verification failed')
  os.replace(temporary,target)
 except zstd.ZstdError as error:
  raise ArchiveError('compress_verify') from error
 finally:temporary.unlink(missing_ok=True)
 return dict(source_sha256=expected,source_size=size,codec='zstd',size=target.stat().st_size)

def unpack(source,target,expected,size):
 target=Path(target);temporary=target.with_suffix(target.suffix+'.partial')
 try:
  with temporary.open('wb') as dst:actual=decoded_checksum(source,dst)
  if actual!=(expected,size):raise ValueError('Restored video checksum or size mismatch')
  os.replace(temporary,target)
 except zstd.ZstdError as error:
  raise ArchiveError('restore_verify') from error
 finally:temporary.unlink(missing_ok=True)
