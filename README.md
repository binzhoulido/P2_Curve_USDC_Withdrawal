# README.md

## Single-Sided USDC Withdrawal From Curve USDC/crvUSD Pool Using Anvil + Python

This project demonstrates withdrawing **single-sided USDC** from the
Curve USDC/crvUSD pool on a **local Ethereum mainnet fork** using
Python + `web3.py`.\
The `withdraw_usdc_from_curve.py` script impersonates a whale LP holder, burns LP tokens, and
withdraws USDC.

------------------------------------------------------------------------

## 📌 1. Running a Mainnet Fork With Foundry Anvil

Install Foundry:

``` bash
curl -L https://foundry.paradigm.xyz | bash
foundryup
```

Get an RPC_KEY from https://www.alchemy.com/

Start a mainnet fork:

``` bash
anvil --fork-url https://eth-mainnet.g.alchemy.com/v2/RPC_KEY
```

This launches:

-   A local RPC at `http://127.0.0.1:8545`
-   Full Ethereum state
-   Ability to impersonate any address

Keep Anvil running in a separate terminal.

------------------------------------------------------------------------

## 📌 2. Install Python Dependencies

``` bash
pip install -r requirements.txt
```

`requirements.txt`:

    web3>=6.0.0,<7.0.0

------------------------------------------------------------------------

## 📌 3. Finding a Whale Address (Large LP Holder)

We searched Etherscan for large LP holders:

https://etherscan.io/address/0x4DEcE678ceceb27446b35C672dC7d61F30bAD69E#tokentxns

Excerpt from the **Holders** tab:

  ----------------------------------------------------------------------------------
  Rank         Address                      LP Amount               Notes
  ------------ ---------------------------- ----------------------- ----------------
  1            Contract                     38M                     Cannot
                                                                    impersonate

  2            Contract                     35M                     Cannot
                                                                    impersonate

  **3**        **0xf4D898ae...b8dc7Ab19**   **93k LP**              **EOA →
                                                                    impersonable**
  ----------------------------------------------------------------------------------

We choose **Rank #3** because:

-   It is the **first EOA** (externally owned account)
-   EOAs can be impersonated in Anvil
-   It holds enough LP tokens for a meaningful withdrawal

Whale address used:

    0xf4D898ae2bc5C83E7638DB434f33Dceb8dc7Ab19

------------------------------------------------------------------------

## 📌 4. Why `USDC_INDEX = 0`

We inspect the pool's `coins(i)` mapping:

    coins(0) → USDC
    coins(1) → crvUSD

Thus:

    USDC_INDEX = 0

This ensures single-sided withdrawal returns **USDC**, not crvUSD.

------------------------------------------------------------------------

## 📌 5. Running the Script

``` bash
python withdraw_usdc_from_curve.py
```

The script performs:

-   Connect to Anvil\
-   Impersonate whale\
-   Approve LP tokens\
-   Withdraw USDC\
-   Print final balances

------------------------------------------------------------------------

## 📌 6. Sample Execution Output

Below is the actual output from a full run of the script:

    Connected to Anvil ✓
    Impersonating whale: 0xf4D898ae2bc5C83E7638DB434f33Dceb8dc7Ab19

    LP before: 93452365630236861929329
    LP to redeem (10.0%): 9345236563023687057408

    Expected USDC (raw): 9554730419
    Expected USDC: 9554.730419

    USDC before: 0.000000

    Approving LP tokens to Curve pool...
    Approve transaction status: 1 (1 = success)

    Using min_amount (USDC raw): 9459183114
    Calling remove_liquidity_one_coin to withdraw USDC...
    Withdraw transaction status: 1 (1 = success)
    Gas used: 135311

    --- Final Balances ---
    LP before : 93452365630236861929329
    LP after  : 84107129067213174871921
    LP burned : 9345236563023687057408

    USDC before : 0.000000
    USDC after  : 9554.730419
    USDC received: 9554.730419

------------------------------------------------------------------------

## 📌 7. Low-Level RPC Trace (Anvil Internal Execution)

During execution, Anvil logs RPC calls:

    eth_sendTransaction
      Transaction: 0x4aa6dbe...
      Gas used: 48609
      Block: 23960026

    eth_sendTransaction
      Transaction: 0x83ece69...
      Gas used: 135311
      Block: 23960027

    eth_call
    eth_chainId
    eth_estimateGas
    ...

This confirms:

-   First tx = **approve()**
-   Second tx = **remove_liquidity_one_coin()**

------------------------------------------------------------------------

## ✔ Summary

This project fulfills the assignment requirements:

-   Python + web3.py\
-   Works on a local mainnet fork\
-   Uses impersonation\
-   Burns LP tokens\
-   Withdraws single-sided USDC\
-   Includes reproducible instructions and verifiable runtime output
