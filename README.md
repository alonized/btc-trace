# btc-trace

A quick first look at a bitcoin address you found in a scam message, a ransom note or a donation link.

```
$ btc-trace bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq

bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq
  type        native segwit (P2WPKH)
  balance     0.01234567 BTC
  received    3.20000000 BTC
  txs         41
  last tx     2024-11-02
  got from    bc1q...  ×6
  sent to     3Kz...   ×9
  explorer    https://mempool.space/address/bc1q...
```
<sub>example output</sub>

- **Validates offline first**: base58check and bech32/bech32m checksums are verified locally, so typos and fake addresses get caught before any request.
- **Address type**: legacy, P2SH, native segwit or taproot. Hints at the wallet software used.
- **Counterparties**: which addresses it receives from and pays to most often. Repeated counterparties are where to look next (exchanges, mixers, the scammer's other wallets).
- Free [mempool.space](https://mempool.space) API, no key, read-only.

```bash
pip install git+https://github.com/alonized/btc-trace
btc-trace <address> --top 10
btc-trace <address> --json
```

MIT
