from solcx import compile_standard, install_solc
from web3 import Web3
import json

# 1. Install Solidity compiler

install_solc("0.8.17")

# 2. Read contract
with open("contracts/NewsStorage.sol", "r") as file:
    contract_source = file.read()

# 3. Compile contract
compiled_sol = compile_standard(
    {
        "language": "Solidity",
        "sources": {"NewsStorage.sol": {"content": contract_source}},
        "settings": {"outputSelection": {"*": {"*": ["abi", "evm.bytecode"]}}},
    },
    solc_version="0.8.17",
)
abi = compiled_sol["contracts"]["NewsStorage.sol"]["NewsStorage"]["abi"]
bytecode = compiled_sol["contracts"]["NewsStorage.sol"]["NewsStorage"]["evm"]["bytecode"]["object"]

# Save ABI for later use
with open("NewsStorage_abi.json", "w") as f:
    json.dump(abi, f)

# 4. Connect to Ganache
ganache_url = "http://127.0.0.1:7545"
web3 = Web3(Web3.HTTPProvider(ganache_url))
account = web3.eth.accounts[0]
private_key = "0x91801ff889ec009caa5c39fd23313cf88c7c0b04b0394a45d918838ea0e369e3"  # copy from Ganache GUI

# 5. Deploy
NewsStorage = web3.eth.contract(abi=abi, bytecode=bytecode)

tx = NewsStorage.constructor().build_transaction({
    "from": account,
    "nonce": web3.eth.get_transaction_count(account),
    "gas": 2000000,
    "gasPrice": web3.to_wei("50", "gwei"),
})

signed_tx = web3.eth.account.sign_transaction(tx, private_key=private_key)
tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)
tx_receipt = web3.eth.wait_for_transaction_receipt(tx_hash)

print("Contract deployed at:", tx_receipt.contractAddress)

# Persist deployed address for client scripts
with open("deployed_address.txt", "w") as addr_file:
    addr_file.write(tx_receipt.contractAddress)


