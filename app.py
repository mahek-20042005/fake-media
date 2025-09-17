from flask import Flask, render_template_string, request
from web3 import Web3
import os, json, joblib, numpy as np
from scipy.sparse import hstack
from preprocessing import Preprocessor

app = Flask(__name__)

# ---- Config ----
RPC_URL = os.getenv("RPC_URL", "http://127.0.0.1:7545")
web3 = Web3(Web3.HTTPProvider(RPC_URL))

with open("NewsStorage_abi.json") as f:
    ABI = json.load(f)
if os.path.exists("deployed_address.txt"):
    with open("deployed_address.txt") as f:
        CONTRACT_ADDR = f.read().strip()
else:
    CONTRACT_ADDR = os.getenv("CONTRACT_ADDRESS", "0x0000000000000000000000000000000000000000")
contract = web3.eth.contract(address=CONTRACT_ADDR, abi=ABI)

PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")
ACCOUNT = web3.eth.account.from_key(PRIVATE_KEY).address if PRIVATE_KEY else None

# ---- ML ----
model = joblib.load("fake_news_model.pkl")
vectorizer = joblib.load("vectorizer.pkl")
preprocessor = Preprocessor()

def classify(text: str):
    cleaned = preprocessor.clean_text(text)
    processed = preprocessor.nltk_preprocess(cleaned)
    if not processed.strip() or len(processed.split()) < 3:
        return None, "Input too short"
    X_vec = vectorizer.transform([processed])
    try:
        sentiment = np.array([preprocessor.get_sentiment(processed)]).reshape(-1, 1)
        X_final = hstack([X_vec, sentiment])
        pred = model.predict(X_final)[0]
    except Exception:
        pred = model.predict(X_vec)[0]
    label = True if pred == 1 else False
    return label, ("Real" if label else "Fake")

def store(text: str, label: bool, source: str, author: str):
    if not ACCOUNT or not PRIVATE_KEY:
        raise RuntimeError("Missing PRIVATE_KEY env var")
    nonce = web3.eth.get_transaction_count(ACCOUNT)
    content_hash = web3.keccak(text=text)
    previous_id = contract.functions.newsCount().call()
    tx = contract.functions.storeNews(text, bool(label), source, author, content_hash, previous_id).build_transaction({
        "from": ACCOUNT,
        "nonce": nonce,
        "gas": 2_000_000,
        "gasPrice": web3.to_wei("50", "gwei"),
    })
    signed = web3.eth.account.sign_transaction(tx, PRIVATE_KEY)
    tx_hash = web3.eth.send_raw_transaction(signed.rawTransaction)
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt

TEMPLATE = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Fake News + Blockchain</title>
    <style>
      body { font-family: Arial, sans-serif; margin: 2rem; }
      input, textarea { width: 100%; padding: .6rem; margin: .3rem 0; }
      button { padding: .6rem 1rem; }
      .row { display: flex; gap: 1rem; }
      .col { flex: 1; }
      .card { border: 1px solid #eee; padding: 1rem; border-radius: 8px; }
      .muted { color: #777; }
      .ok { color: green; }
      .bad { color: #b00; }
    </style>
  </head>
  <body>
    <h2>Fake News Detection + Blockchain</h2>
    <form method="post">
      <label>News text</label>
      <textarea name="text" rows="6" required>{{ text or '' }}</textarea>
      <div class="row">
        <div class="col">
          <label>Source (URL or publisher)</label>
          <input name="source" value="{{ source or '' }}" />
        </div>
        <div class="col">
          <label>Author/Handle</label>
          <input name="author" value="{{ author or '' }}" />
        </div>
      </div>
      <button name="action" value="classify">Classify</button>
      <button name="action" value="store" {% if label is none %}disabled{% endif %}>Store on-chain</button>
    </form>

    <div class="row" style="margin-top:1rem;">
      <div class="col card">
        <div>Classification: {% if label is none %}<span class="muted">n/a</span>{% elif label %}<span class="ok">Real</span>{% else %}<span class="bad">Fake</span>{% endif %}</div>
        <div>Tx Hash: {{ tx_hash or '' }}</div>
        <div>Record ID: {{ record_id or '' }}</div>
      </div>
      <div class="col card">
        <div class="muted">RPC {{ rpc }}</div>
        <div class="muted">Contract {{ addr }}</div>
        <div class="muted">Account {{ account or 'not set' }}</div>
      </div>
    </div>
  </body>
 </html>
"""

@app.get("/")
def index_get():
    return render_template_string(TEMPLATE, label=None, tx_hash=None, record_id=None, text=None, source=None, author=None, rpc=RPC_URL, addr=CONTRACT_ADDR, account=ACCOUNT)

@app.post("/")
def index_post():
    text = request.form.get("text", "").strip()
    source = request.form.get("source", "").strip()
    author = request.form.get("author", "").strip()
    action = request.form.get("action")

    label = None
    tx_hash = None
    record_id = None

    if action == "classify":
        label, _ = classify(text)
    elif action == "store":
        label, _ = classify(text)
        if label is not None:
            receipt = store(text, label, source, author)
            tx_hash = receipt.transactionHash.hex()
            record_id = contract.functions.newsCount().call()

    return render_template_string(TEMPLATE, label=label, tx_hash=tx_hash, record_id=record_id, text=text, source=source, author=author, rpc=RPC_URL, addr=CONTRACT_ADDR, account=ACCOUNT)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

