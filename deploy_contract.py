import json
import solcx
from web3 import Web3
from eth_account import Account
import os

# --- Configuration ---
GANACHE_URL = "http://127.0.0.1:8545" # Default Ganache RPC server URL
# ⚠️ Ensure this is the CORRECT private key for Account (0) from your CURRENT Ganache instance!
PRIVATE_KEY = "0xebb2c998ac8efd94ea4d080593dc60915ba84df3f9b6e4f694b2bb30b67e16ec"

SOLIDITY_SOURCE_PATH = os.path.join("contracts", "PredictionLogger.sol")
CONTRACT_NAME = "PredictionLogger"
OUTPUT_FILE = "contract_info.json"


def compile_and_deploy():
    """Compile and deploy the Solidity  contract to Ganache."""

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
        # Use a highly stable version and set the EVM version
        SOLC_VERSION = "0.8.19"
        EVM_VERSION = "istanbul" 
        
        print(f"📦 Ensuring solc version {SOLC_VERSION} is installed...")
        solcx.install_solc(SOLC_VERSION)
        solcx.set_solc_version(SOLC_VERSION) # Explicitly set version

        with open(SOLIDITY_SOURCE_PATH, "r") as file:
            source_code = file.read()

        # Compile with explicit EVM version and optimization disabled
        compiled_sol = solcx.compile_files(
            [SOLIDITY_SOURCE_PATH],
            output_values=["abi", "bin"],
            solc_version=SOLC_VERSION,
            evm_version=EVM_VERSION, # Set EVM target to Istanbul
            optimize=False, # Optimization often causes 'invalid opcode' on older Ganache versions
        )

        contract_id, contract_interface = compiled_sol.popitem()
        abi = contract_interface["abi"]
        bytecode = contract_interface["bin"]
        print(f"✅ Contract compiled successfully with solc {SOLC_VERSION} targeting EVM {EVM_VERSION}.")
    except Exception as e:
        print(f"❌ Compilation failed: {e}")
        return

    # --- Deploy Contract ---
    print("🚀 Deploying contract to Ganache...")
    try:
        # Your contract requires NO arguments in the constructor
        Contract = w3.eth.contract(abi=abi, bytecode=bytecode)

        # Build constructor transaction (no args)
        txn = Contract.constructor().build_transaction({
            "from": deployer_address,
            "nonce": w3.eth.get_transaction_count(deployer_address),
            # Increased gas limit slightly just in case
            "gas": 3_000_000, 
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
        # Display the specific EVM error if available
        error_message = str(e)
        if 'VM Exception' in error_message:
             print("   EVM ERROR: VM Exception while processing transaction (likely invalid opcode or revert).")
             print("   This means the contract code itself failed to run during deployment.")
        else:
             print(f"   Error Details: {e}")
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