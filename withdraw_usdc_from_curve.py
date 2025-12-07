"""
Script: withdraw_usdc_from_curve.py

Description:
    - Connects to a local Ethereum mainnet fork (Anvil).
    - Impersonates a real LP holder ("whale") of the Curve USDC/crvUSD pool.
    - Burns a portion of the LP tokens to withdraw single-sided USDC
      via remove_liquidity_one_coin().
    - Prints LP & USDC balances before and after the withdrawal.

Prerequisites:
    - Anvil running with a mainnet fork, e.g.:
        anvil --fork-url https://eth-mainnet.g.alchemy.com/v2/YOUR_KEY
    - Python dependencies:
        pip install web3

Note:
    - This script is designed for the Curve USDC/crvUSD factory pool at:
        0x4DEcE678ceceb27446b35C672dC7d61F30bAD69E
    - In this pool, coins(0) = USDC, coins(1) = crvUSD.
"""

from web3 import Web3

# -----------------------
# Configuration constants
# -----------------------

# Local Anvil RPC endpoint
ANVIL_RPC = "http://127.0.0.1:8545"

# Curve USDC/crvUSD pool (factory pool) on Ethereum mainnet
CURVE_POOL_ADDRESS = Web3.to_checksum_address(
    "0x4DEcE678ceceb27446b35C672dC7d61F30bAD69E"
)

# USDC token on Ethereum mainnet (coins(0) in this pool)
USDC_ADDRESS = Web3.to_checksum_address(
    "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
)

# An LP holder (whale) address from the pool's LP token "Holders" tab on Etherscan
WHALE_ADDRESS = Web3.to_checksum_address(
    "0xf4D898ae2bc5C83E7638DB434f33Dceb8dc7Ab19"
)

# Fraction of whale's LP balance to withdraw
LP_REDEEM_RATIO = 0.10  # 10%

# For this pool: coins(0) = USDC, coins(1) = crvUSD
USDC_INDEX = 0


# -------------
# ABI fragments
# -------------

# Minimal ABI for the Curve pool functions we need
CURVE_POOL_ABI = [
    {
        "name": "coins",
        "outputs": [{"type": "address", "name": ""}],
        "inputs": [{"type": "uint256", "name": "i"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "name": "calc_withdraw_one_coin",
        "outputs": [{"type": "uint256", "name": ""}],
        "inputs": [
            {"type": "uint256", "name": "_token_amount"},
            {"type": "int128", "name": "i"},
        ],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "name": "remove_liquidity_one_coin",
        "outputs": [],
        "inputs": [
            {"type": "uint256", "name": "_token_amount"},
            {"type": "int128", "name": "i"},
            {"type": "uint256", "name": "min_amount"},
        ],
        "stateMutability": "nonpayable",
        "type": "function",
    },
]

# Minimal ERC20 ABI: decimals, balanceOf, approve
ERC20_ABI = [
    {
        "constant": True,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "constant": True,
        "inputs": [{"name": "account", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function",
    },
    {
        "constant": False,
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
]


# ---------------
# Helper functions
# ---------------

def setup_web3() -> Web3:
    """
    Connect to the local Anvil node and return a Web3 instance.
    """
    w3 = Web3(Web3.HTTPProvider(ANVIL_RPC))
    assert w3.is_connected(), "Web3 not connected! Is Anvil running?"
    return w3


def impersonate(w3: Web3, address: str) -> None:
    """
    Use Anvil's custom RPC methods to impersonate an account and
    ensure it has enough ETH for gas.
    """
    # Enable impersonation for the given address
    w3.provider.make_request("anvil_impersonateAccount", [address])

    # Top up the address with some ETH (value is arbitrary on a fork)
    w3.provider.make_request(
        "anvil_setBalance",
        [address, hex(10**21)],  # ~0.001 ETH in wei
    )


def get_lp_contract(w3: Web3):
    """
    For this factory pool, the LP token contract *is* the pool contract itself.
    We interact with it using an ERC20 ABI.
    """
    return w3.eth.contract(address=CURVE_POOL_ADDRESS, abi=ERC20_ABI)


# -------
# Main run
# -------

def main():
    # 1. Connect to Anvil
    w3 = setup_web3()
    print("Connected to Anvil ✓")

    # 2. Build contract instances
    pool = w3.eth.contract(address=CURVE_POOL_ADDRESS, abi=CURVE_POOL_ABI)
    lp_token = get_lp_contract(w3)
    usdc = w3.eth.contract(address=USDC_ADDRESS, abi=ERC20_ABI)

    # 3. Impersonate the LP whale
    impersonate(w3, WHALE_ADDRESS)
    print(f"Impersonating whale: {WHALE_ADDRESS}")

    # 4. Query LP balance before withdrawal
    lp_before = lp_token.functions.balanceOf(WHALE_ADDRESS).call()
    print(f"LP before: {lp_before}")

    if lp_before == 0:
        raise RuntimeError("Whale has 0 LP tokens; choose another address.")

    # Decide how much LP to redeem
    amount_to_redeem = int(lp_before * LP_REDEEM_RATIO)
    print(f"LP to redeem ({LP_REDEEM_RATIO * 100:.1f}%): {amount_to_redeem}")

    # 5. Estimate how much USDC we'll get from burning this LP
    expected_usdc_raw = pool.functions.calc_withdraw_one_coin(
        amount_to_redeem,
        USDC_INDEX,
    ).call()

    usdc_decimals = usdc.functions.decimals().call()
    expected_usdc = expected_usdc_raw / (10 ** usdc_decimals)

    print(f"Expected USDC (raw): {expected_usdc_raw}")
    print(f"Expected USDC: {expected_usdc:.6f}")

    if expected_usdc_raw == 0:
        raise RuntimeError(
            "Expected 0 USDC out; try increasing LP_REDEEM_RATIO or checking pool state."
        )

    # 6. Get USDC balance before withdrawal
    usdc_before_raw = usdc.functions.balanceOf(WHALE_ADDRESS).call()
    usdc_before = usdc_before_raw / (10 ** usdc_decimals)
    print(f"USDC before: {usdc_before:.6f}")

    # 7. Approve the pool to spend the whale's LP tokens
    print("Approving LP tokens to Curve pool...")
    tx_approve = lp_token.functions.approve(
        CURVE_POOL_ADDRESS,
        amount_to_redeem,
    ).transact({"from": WHALE_ADDRESS})
    receipt_approve = w3.eth.wait_for_transaction_receipt(tx_approve)
    print(f"Approve transaction status: {receipt_approve.status} (1 = success)")

    # 8. Perform single-sided withdrawal into USDC
    #    min_amount is set to 99% of the expected amount as a simple slippage tolerance.
    min_amount = int(expected_usdc_raw * 99 // 100)
    print(f"Using min_amount (USDC raw): {min_amount}")

    print("Calling remove_liquidity_one_coin to withdraw USDC...")
    tx_withdraw = pool.functions.remove_liquidity_one_coin(
        amount_to_redeem,
        USDC_INDEX,
        min_amount,
    ).transact({"from": WHALE_ADDRESS})
    receipt_withdraw = w3.eth.wait_for_transaction_receipt(tx_withdraw)
    print(f"Withdraw transaction status: {receipt_withdraw.status} (1 = success)")
    print(f"Gas used: {receipt_withdraw.gasUsed}")

    # 9. Query balances after withdrawal
    lp_after = lp_token.functions.balanceOf(WHALE_ADDRESS).call()
    usdc_after_raw = usdc.functions.balanceOf(WHALE_ADDRESS).call()
    usdc_after = usdc_after_raw / (10 ** usdc_decimals)

    lp_burned = lp_before - lp_after
    usdc_received_raw = usdc_after_raw - usdc_before_raw
    usdc_received = usdc_received_raw / (10 ** usdc_decimals)

    # 10. Print a summary
    print("\n--- Final Balances ---")
    print(f"LP before : {lp_before}")
    print(f"LP after  : {lp_after}")
    print(f"LP burned : {lp_burned}")

    print(f"USDC before : {usdc_before:.6f}")
    print(f"USDC after  : {usdc_after:.6f}")
    print(f"USDC received: {usdc_received:.6f}")


if __name__ == "__main__":
    main()
