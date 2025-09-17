#Connects to Ganache at http://127.0.0.1:7545.
#Loads the contract ABI (NewsStorage_abi.json) and deployed contract address.
#Loads your ML model (fake_news_model.pkl) + preprocessing.
#Waits for you to type news text.
#Classifies it as Real ✅ or Fake ❌.
#Builds a transaction with storeNews(news_text, label) → signs it with your private key.
#Sends it to Ganache, waits for block confirmation, and prints the transaction hash.

from web3 import Web3
import joblib
import numpy as np
from scipy.sparse import hstack
from preprocessing import Preprocessor
import json
import os

# ----------------- Blockchain Setup -----------------
import os
rpc_url = os.getenv("RPC_URL", "http://127.0.0.1:7545")
web3 = Web3(Web3.HTTPProvider(rpc_url))

with open("NewsStorage_abi.json") as f:
    abi = json.load(f)

# Replace with your deployed contract address
# Load from file if present (written by deploy script)
if os.path.exists("deployed_address.txt"):
    with open("deployed_address.txt", "r") as f:
        contract_address = f.read().strip()
else:
    contract_address = "0x8FAb9672EBeDb59C2fDEC754F8814AbAdB47af67"  # fallb
    
contract = web3.eth.contract(address=contract_address, abi=abi)

# Replace with your Ganache private key; derive account from key
private_key = "0x91801ff889ec009caa5c39fd23313cf88c7c0b04b0394a45d918838ea0e369e3"
account = web3.eth.account.from_key(private_key).address

# ----------------- ML Setup -----------------
model = joblib.load("fake_news_model.pkl")
vectorizer = joblib.load("vectorizer.pkl")
preprocessor = Preprocessor()

def classify_news(news_text):
    """Run ML classifier to label news as Real/Fake"""
    text_cleaned = preprocessor.clean_text(news_text)
    text_processed = preprocessor.nltk_preprocess(text_cleaned)

    if not text_processed.strip() or len(text_processed.split()) < 3:
        return None, "⚠️ Input too short to classify"

    # Vectorize + sentiment
    X_vec = vectorizer.transform([text_processed])
    sentiment = np.array([preprocessor.get_sentiment(text_processed)]).reshape(-1, 1)

    try:
        X_final = hstack([X_vec, sentiment])
        prediction = model.predict(X_final)[0]
    except ValueError:
        prediction = model.predict(X_vec)[0]

    label = True if prediction == 1 else False
    return label, ("Real News" if label else "Fake News")

def store_on_blockchain(news_text, label, source, author):
    """Store news + classification + metadata on blockchain"""
    nonce = web3.eth.get_transaction_count(account)
    content_hash = web3.keccak(text=news_text)
    previous_id = contract.functions.newsCount().call()

    tx = contract.functions.storeNews(
        news_text,
        bool(label),
        source,
        author,
        content_hash,
        previous_id
    ).build_transaction({
        "from": account,
        "nonce": nonce,
        "gas": 2000000,
        "gasPrice": web3.to_wei("50", "gwei")
    })

    signed_tx = web3.eth.account.sign_transaction(tx, private_key)
    tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt

# ----------------- Main -----------------
if __name__ == "__main__":
    print("Fake News Detection + Blockchain Integration")
    while True:
        news = input("\nEnter news text (or 'exit' to quit): ")
        if news.lower() == "exit":
            break

        label, result = classify_news(news)
        print("Result:", result)

        if label is not None:
            source = input("Source (URL or publisher): ")
            author = input("Author/Handle (optional): ")
            # Persist latest input for other scripts to consume
            try:
                with open("latest_news.txt", "w", encoding="utf-8") as f:
                    f.write(news)
                with open("latest_source.txt", "w", encoding="utf-8") as f:
                    f.write(source)
                with open("latest_author.txt", "w", encoding="utf-8") as f:
                    f.write(author)
            except Exception:
                pass
            receipt = store_on_blockchain(news, label, source, author)
            print(f"Stored on blockchain in Tx: {receipt.transactionHash.hex()}")
