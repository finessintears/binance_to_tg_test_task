import asyncio
import decimal
import websockets
import json
import logging

logger = logging.getLogger(__name__)

with open('cfg.json', 'r') as f:
    cfg = json.load(f)

TICKERS = cfg['TICKERS']
X = cfg['X']

STREAMS = []
for ticker in TICKERS:
    STREAMS.append(f"{ticker}@depth20@100ms")

BASE_URL = "wss://stream.binance.com:9443/stream?streams="
URL = BASE_URL + "/".join(STREAMS)

async def binance_ws(alert_queue):
    logger.info(f"Connecting to Binance WS: {URL}")
    
    async with websockets.connect(URL) as websocket:
        logger.info("Successfully connected to Binance WS")
        
        while True:
            try:
                message = await websocket.recv()
                data = json.loads(message)

                stream_name = data['stream']
                payload = data['data']

                bids = payload['bids']
                asks = payload['asks'] 

                top_10_bids_vol = 0
                top_10_asks_vol = 0
                for i in range(10):
                    top_10_bids_vol += decimal.Decimal(bids[i][1])
                    top_10_asks_vol += decimal.Decimal(asks[i][1])  

                imbalance = (top_10_bids_vol - top_10_asks_vol) / (top_10_bids_vol + top_10_asks_vol)

                if imbalance > X:
                    logger.info(f"Imbalance detected on {stream_name}: {imbalance:.4f} > {X}")
                    alert_queue.put_nowait((stream_name, imbalance, bids[0][0], asks[0][0]))
            except websockets.ConnectionClosed:
                logger.warning("Binance WS Connection closed")
                break
            except Exception as e:
                logger.error(f"Error in Binance WS: {e}", exc_info=True)

if __name__ == "__main__":
    # Для теста настройки логирования при прямом запуске
    logging.basicConfig(level=logging.INFO)
    asyncio.run(binance_ws(asyncio.Queue()))
