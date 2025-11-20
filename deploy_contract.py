import json
import solcx
from web3 import Web3
from eth_account import Account
import os

# --- Configuration ---
GANACHE_URL = "http://127.0.0.1:8545"  # Default Ganache RPC server URL
PRIVATE_KEY = "0x4e113cf707ab4d1e1e985c79ef53c6b7c9b5cf145feafcfc149ff0712c03cd5d"

SOLIDITY_SOURCE_PATH = os.path.join("contracts", "PredictionLogger.sol")
CONTRACT_NAME = "PredictionLogger"
OUTPUT_FILE = "contract_info.json"


def compile_and_deploy():
    """Compile and deploy the Solidity contract to Ganache."""

    if PRIVATE_KEY == "YOUR_GANACHE_PRIVATE_KEY_HERE":
        print("❌ ERROR: Replace placeholder private key with your actual Ganache key.")
        return

    print("🔗 Connecting to Ganache...")
    w3 = Web3(Web3.HTTPProvider(GANACHE_URL))
    if not w3.is_connected():
        print("❌ Failed to connect to Ganache. Ensure it's running on port 8545.")
        return

    # --- Load deployer account ---
    try:
        deployer_account = Account.from_key(PRIVATE_KEY)
        deployer_address = deployer_account.address
        print(f"✅ Using account address: {deployer_address}")
    except Exception as e:
        print(f"❌ Invalid private key: {e}")
        return

    # --- Compile Solidity Contract ---
    print(f"🛠 Compiling {SOLIDITY_SOURCE_PATH}...")
    try:
        SOLC_VERSION = "0.8.20"
        print(f"📦 Ensuring solc version {SOLC_VERSION} is installed...")
        solcx.install_solc(SOLC_VERSION)

        with open(SOLIDITY_SOURCE_PATH, "r") as file:
            source_code = file.read()

        # Simple pragma safety check
        if "pragma solidity" in source_code:
            line = source_code.splitlines()[0]
            if "^0.8." not in line:
                print("⚠️ WARNING: Your pragma may mismatch the compiler version (expected ^0.8.x).")

        compiled_sol = solcx.compile_files(
            [SOLIDITY_SOURCE_PATH],
            output_values=["abi", "bin"],
            solc_version=SOLC_VERSION,
            optimize=False,  # disable optimizer to prevent invalid opcode issues
        )

        contract_id, contract_interface = compiled_sol.popitem()
        abi = contract_interface["abi"]
        bytecode = contract_interface["bin"]
        print("✅ Contract compiled successfully.")
    except Exception as e:
        print(f"❌ Compilation failed: {e}")
        return

    # --- Deploy Contract ---
    print("🚀 Deploying contract to Ganache...")
    try:
        Contract = w3.eth.contract(abi=abi, bytecode=bytecode)

        # Build constructor transaction (no args)
        txn = Contract.constructor().build_transaction({
            "from": deployer_address,
            "nonce": w3.eth.get_transaction_count(deployer_address),
            "gas": 2_500_000,
            "gasPrice": w3.eth.gas_price,
        })

        signed_txn = w3.eth.account.sign_transaction(txn, private_key=PRIVATE_KEY)
        tx_hash = w3.eth.send_raw_transaction(signed_txn.raw_transaction)

        print("⏳ Waiting for transaction to be mined...")
        tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

        contract_address = tx_receipt.contractAddress
        print(f"✅ Contract deployed successfully at address: {contract_address}")
    except Exception as e:
        print("❌ Deployment failed:")
        print(e)
        if hasattr(e, "args") and len(e.args) > 0 and isinstance(e.args[0], dict):
            print("🧩 Detailed EVM Error:", json.dumps(e.args[0], indent=4))
        print("💡 HINT: Check if your constructor needs parameters, or downgrade pragma to ^0.8.20.")
        return

    # --- Save contract info ---
    try:
        contract_info = {"abi": abi, "address": contract_address}
        with open(OUTPUT_FILE, "w") as f:
            json.dump(contract_info, f, indent=4)
        print(f"📁 Contract ABI and address saved to {OUTPUT_FILE}")
    except Exception as e:
        print(f"⚠️ Could not save contract info: {e}")


if __name__ == "__main__":
    compile_and_deploy()
