import re
import sys

p = sys.argv[1]
s = open(p).read()
s = s.replace("demo=True", "testnet=True").replace("demo=demo", "testnet=True").replace("testnet=False", "testnet=True")
s = s.replace("testnet=testnet", "testnet=True")
# the sync client pings the spot host when it is created
s = re.sub(r"return Client\((.*)testnet=True\)", r"return Client(\1testnet=True, ping=False)", s)
s = re.sub(r"Client\(api_key, api_secret", "Client(futures_api_key, futures_api_secret", s)
s = re.sub(r"Client\(\n\s+api_key, api_secret", "Client(futures_api_key, futures_api_secret", s)
open(p, "w").write(s)
