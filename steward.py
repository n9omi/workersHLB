"""Offline steward utilities. Never place the private key on the relay."""
import base64
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

CHOICES = ['More work','Less work','No change','Mixed effects','Unsure or not applicable']
os.umask(0o077)

def decrypt(key, envelope):
    raw = {k:base64.b64decode(v,validate=True) for k,v in envelope.items()}
    secret = key.decrypt(raw['wrapped'],padding.OAEP(padding.MGF1(hashes.SHA256()),hashes.SHA256(),None))
    return json.loads(AESGCM(secret).decrypt(raw['iv'],raw['body'],None))

def main():
    cmd,*args=sys.argv[1:]
    if cmd=='keygen':
        priv,pub=map(Path,args)
        if priv.exists() or pub.exists(): sys.exit('Choose fresh output paths.')
        key=rsa.generate_private_key(public_exponent=65537,key_size=3072)
        priv.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        spki=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
        pub.write_text(json.dumps({'spki':base64.b64encode(spki).decode()}))
        return
    if cmd not in ('release','read'): sys.exit('Use keygen, read or release; see README.')
    private, database, *outputs=args
    key=serialization.load_pem_private_key(Path(private).read_bytes(),password=None)
    counts=[0]*len(CHOICES)
    with sqlite3.connect(Path(database).resolve().as_uri()+'?mode=ro',uri=True) as db:
        for (row,) in db.execute('select envelope from envelopes order by rowid'):
            try:
                answer=decrypt(key,json.loads(row))
                if not isinstance(answer,dict): continue
                if cmd=='read': print(json.dumps(answer,ensure_ascii=True))
                if answer.get('opt') is True and answer.get('impact') in CHOICES: counts[CHOICES.index(answer['impact'])]+=1
            except (KeyError,TypeError,ValueError,InvalidTag): continue
    if cmd=='release':
        path=Path(outputs[0])
        prior=json.loads(path.read_text())['counts'] if path.exists() else [0]*len(CHOICES)
        if any(a<b for a,b in zip(counts,prior)) or sum(counts)-sum(prior)<10:
            sys.exit('No release: need at least ten additional opted-in answers from the cumulative snapshot.')
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(counts=counts,released=datetime.now(timezone.utc).isoformat(timespec='minutes'))))
        tmp.replace(path)

if __name__=='__main__': main()
