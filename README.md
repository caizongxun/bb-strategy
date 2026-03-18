# BB Strategy

Bollinger Band Middle-Band Bounce Strategy + Grid Config

## 安裝

```bash
git clone https://github.com/caizongxun/bb-strategy
cd bb-strategy
pip install -r requirements.txt
```

## 執行

```bash
python app.py
```

開瀏覽器後輸入: `http://localhost:5002`

## 功能

- **回測** - 選擇幣對/時間框架/BB 參數/TP SL，麮出勝率、總損益、交易明細
- **即時訊號** - 自動刷新，顯示 LONG/SHORT/WAIT，支援即時下單 (Bybit Demo)
- **網格設定** - USDT/USDC 穩定幣對 + BTC/ETH 動態格推薦參數

## 策略逿輯

上軌觸碰後回落到中軌 → LONG，下軌觸碰後彈回到中軌 → SHORT
