from web3 import Web3
import json
import os

rpc_url = os.getenv("RPC_URL", "http://127.0.0.1:7545")
web3 = Web3(Web3.HTTPProvider(rpc_url))

with open("NewsStorage_abi.json") as f:
    abi = json.load(f)

# Load latest deployed address if present
if os.path.exists("deployed_address.txt"):
    with open("deployed_address.txt", "r") as f:
        contract_address = f.read().strip()
else:
    contract_address = "0xfdf1976e1622b13628a0037235CA9c122FBf60A6"
contract = web3.eth.contract(address=contract_address, abi=abi)

private_key =  "0x91801ff889ec009caa5c39fd23313cf88c7c0b04b0394a45d918838ea0e369e3"
account = web3.eth.account.from_key(private_key).address


# Store news with metadata
# Prefer latest text from ML script, else ask user
try:
    with open("latest_news.txt", "r", encoding="utf-8") as f:
        content = f.read().strip()
except Exception:
    content = ""
if not content:
    content = input("Enter news text to store: ") or "Some news text"
is_fake = True
# Prefer latest source/author saved by ML script, otherwise prompt
try:
    with open("latest_source.txt", "r", encoding="utf-8") as f:
        source = f.read().strip()
except Exception:
    source = ""
try:
    with open("latest_author.txt", "r", encoding="utf-8") as f:
        author = f.read().strip()
except Exception:
    author = ""
if not source:
    source = input("Source (URL or publisher): ") or "unknown"
if not author:
    author = input("Author/Handle (optional): ") or "unknown"
content_hash = web3.keccak(text=content)
previous_id = contract.functions.newsCount().call()

tx = contract.functions.storeNews(
    content,
    is_fake,
    source,
    author,
    content_hash,
    previous_id
).build_transaction({
    "from": account,
    "nonce": web3.eth.get_transaction_count(account),
    "gas": 2000000,
    "gasPrice": web3.to_wei("50", "gwei"),
})
signed_tx = web3.eth.account.sign_transaction(tx, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)
receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
print("Stored in Tx:", receipt.transactionHash.hex())

# Retrieve last news and print fields clearly
last_id = contract.functions.newsCount().call()
stored = contract.functions.getNews(last_id).call()
print("Record ID:", last_id)
print("Content:", stored[0])
print("Is Fake:", stored[1])
print("Source:", stored[2])
print("Author:", stored[3])
print("Timestamp:", stored[4])
print("Content Hash:", stored[5].hex() if hasattr(stored[5], 'hex') else stored[5])
print("Previous ID:", stored[6])
