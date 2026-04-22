"""
Streamlit-based lightweight UI for the Binance Futures trading bot.
Provides a web interface for placing MARKET, LIMIT, and STOP_LIMIT orders.
"""

import streamlit as st
import os
from decimal import Decimal
from dotenv import load_dotenv
from bot.client import BinanceClient
from bot.validators import validate_order
from bot.orders import place_order

# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Binance Futures Trading Bot",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .success-box {
        background-color: #d4edda;
        color: #155724;
        padding: 15px;
        border-radius: 5px;
        border-left: 4px solid #28a745;
        margin: 10px 0;
    }
    .error-box {
        background-color: #f8d7da;
        color: #721c24;
        padding: 15px;
        border-radius: 5px;
        border-left: 4px solid #f5c6cb;
        margin: 10px 0;
    }
    .info-box {
        background-color: #d1ecf1;
        color: #0c5460;
        padding: 15px;
        border-radius: 5px;
        border-left: 4px solid #17a2b8;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

def initialize_client():
    """Initialize Binance client with environment credentials."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    
    if not api_key or not api_secret or api_key == "YOUR_API_KEY":
        return None, "❌ Missing or invalid credentials. Please set BINANCE_API_KEY and BINANCE_API_SECRET in .env file."
    
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
        return client, None
    except Exception as e:
        return None, f"❌ Failed to initialize client: {str(e)}"

def get_mark_price(client, symbol):
    """Fetch current mark price for symbol."""
    try:
        mark_data = client.futures_mark_price(symbol=symbol)
        return float(mark_data["markPrice"])
    except Exception as e:
        return None

def get_price_band_info(client, symbol):
    """Get PRICE_FILTER and PERCENT_PRICE info for symbol."""
    try:
        exchange_info = client.futures_exchange_info()
        for sym_info in exchange_info["symbols"]:
            if sym_info["symbol"] == symbol:
                price_filter = next((f for f in sym_info["filters"] if f["filterType"] == "PRICE_FILTER"), None)
                percent_price = next((f for f in sym_info["filters"] if f["filterType"] == "PERCENT_PRICE_BY_SIDE"), None)
                lot_size = next((f for f in sym_info["filters"] if f["filterType"] == "LOT_SIZE"), None)
                return price_filter, percent_price, lot_size
        return None, None, None
    except Exception as e:
        return None, None, None


def format_usdt(value):
    """Format a numeric price as USDT or return N/A for missing/invalid values."""
    try:
        if value in (None, "", 0, "0", "0.0"):
            return "N/A"
        return f"${float(value):,.2f}"
    except (TypeError, ValueError):
        return "N/A"

# Main UI
st.title("📊 Binance Futures Trading Bot")
st.markdown("Place MARKET, LIMIT, and STOP_LIMIT orders on Binance Futures Testnet")

# Check credentials
client, error_msg = initialize_client()
if error_msg:
    st.error(error_msg)
    st.stop()

# Sidebar: Info and logs
with st.sidebar:
    st.header("📋 Order Information")
    st.markdown("**Supported Order Types:**")
    st.markdown("- 🟢 **MARKET**: Instant execution at current price")
    st.markdown("- 🔵 **LIMIT**: Place order at specific price (GTC)")
    st.markdown("- 🟠 **STOP_LIMIT**: Trigger at stop price, execute at limit price")
    
    st.markdown("---")
    st.markdown("**Network:** Binance Futures Testnet (USDT-M)")
    st.markdown("**Min Notional:** 100 USDT")
    
    st.markdown("---")
    if st.button("📖 View Recent Logs"):
        st.session_state.show_logs = not st.session_state.get("show_logs", False)

# Main form
st.subheader("Place an Order")

col1, col2 = st.columns(2)

with col1:
    # Symbol input
    symbol = st.text_input(
        "Symbol",
        value="BTCUSDT",
        placeholder="e.g., BTCUSDT, ETHUSDT",
        help="Trading pair symbol (e.g., BTCUSDT)"
    ).upper()
    
    # Get mark price
    if symbol:
        mark_price = get_mark_price(client, symbol)
        if mark_price:
            st.success(f"✓ Mark Price: **${mark_price:,.2f}**")
        else:
            st.warning(f"⚠️ Could not fetch mark price for {symbol}")

with col2:
    # Side selection
    side = st.selectbox(
        "Side",
        options=["BUY", "SELL"],
        help="Order direction"
    )

# Order type selection
order_type = st.selectbox(
    "Order Type",
    options=["MARKET", "LIMIT", "STOP_LIMIT"],
    help="Type of order to place"
)

# Quantity
st.markdown("### Order Details")
col1, col2, col3 = st.columns(3)

with col1:
    quantity = st.number_input(
        "Quantity",
        min_value=0.0001,
        value=0.001,
        step=0.001,
        format="%.8f",
        help="Amount of contract to trade"
    )

# Price inputs based on order type
price = None
stop_price = None

if order_type == "LIMIT":
    with col2:
        price = st.number_input(
            "Price (USDT)",
            min_value=0.0,
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Limit price for order execution"
        )
    
    # Show price band info
    if symbol:
        price_filter, percent_price, lot_size = get_price_band_info(client, symbol)
        if price_filter and mark_price:
            min_price = float(price_filter["minPrice"])
            max_price = float(price_filter["maxPrice"])
            tick_size = float(price_filter["tickSize"])
            
            info_col1, info_col2, info_col3 = st.columns(3)
            with info_col1:
                st.info(f"**Min Price:** ${min_price:,.2f}")
            with info_col2:
                st.info(f"**Max Price:** ${max_price:,.2f}")
            with info_col3:
                st.info(f"**Tick Size:** {tick_size}")

elif order_type == "STOP_LIMIT":
    col2a, col2b = st.columns(2)
    with col2a:
        stop_price = st.number_input(
            "Stop Price (USDT)",
            min_value=0.0,
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Price at which order triggers"
        )
    with col2b:
        price = st.number_input(
            "Limit Price (USDT)",
            min_value=0.0,
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Price at which triggered order executes"
        )
    
    # Show price band info
    if symbol:
        price_filter, percent_price, lot_size = get_price_band_info(client, symbol)
        if price_filter and mark_price:
            min_price = float(price_filter["minPrice"])
            max_price = float(price_filter["maxPrice"])
            tick_size = float(price_filter["tickSize"])
            
            st.info(f"""
            **Price Bands:**
            - Min: ${min_price:,.2f}
            - Max: ${max_price:,.2f}
            - Tick: {tick_size}
            """)

# Order summary
st.markdown("### Order Summary")
summary_col1, summary_col2, summary_col3, summary_col4 = st.columns(4)

with summary_col1:
    st.metric("Symbol", symbol or "—")
with summary_col2:
    st.metric("Side", side)
with summary_col3:
    st.metric("Type", order_type)
with summary_col4:
    st.metric("Quantity", f"{quantity:.8f}")

# Price summary
if order_type == "MARKET":
    st.markdown(f"**Execution:** At market price (approx. ${mark_price:,.2f})")
elif order_type == "LIMIT":
    st.markdown(f"**Execution:** At limit price ${price:,.2f}")
elif order_type == "STOP_LIMIT":
    st.markdown(f"**Trigger:** At ${stop_price:,.2f} → **Execute:** At ${price:,.2f}")

# Place order button
st.markdown("---")
col1, col2, col3 = st.columns([1, 1, 2])

with col1:
    if st.button("✅ Place Order", use_container_width=True, type="primary"):
        with st.spinner("Placing order..."):
            try:
                # Validate input
                validated = validate_order(symbol, side, order_type, quantity, price, stop_price)
                symbol_v, side_v, type_v, qty_v, price_v, stop_v = validated
                
                # Place order
                response = place_order(client, symbol_v, side_v, type_v, qty_v, price_v, stop_v)
                
                if response:
                    order_id = response.get("orderId") or response.get("algoId", "N/A")
                    status = response.get("status") or response.get("algoStatus", "PENDING")
                    executed_qty = response.get("executedQty", 0)
                    avg_price = response.get("avgPrice", 0)
                    avg_price_display = format_usdt(avg_price)
                    
                    st.success(f"""
                    ✅ **Order Placed Successfully!**
                    
                    - **Order ID:** {order_id}
                    - **Status:** {status}
                    - **Executed Qty:** {executed_qty}
                    - **Avg Price:** {avg_price_display}
                    """)
                    
                    st.session_state.last_order = {
                        "symbol": symbol_v,
                        "side": side_v,
                        "type": type_v,
                        "quantity": qty_v,
                        "price": price_v,
                        "stop_price": stop_v,
                        "order_id": order_id,
                        "status": status
                    }
                else:
                    st.error("❌ Order placement failed. Check logs for details.")
                    
            except ValueError as e:
                st.error(f"❌ Validation Error: {str(e)}")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

with col2:
    if st.button("🔄 Reset Form", use_container_width=True):
        st.rerun()

# Show recent logs if requested
if st.session_state.get("show_logs", False):
    st.markdown("---")
    st.subheader("📝 Recent Logs")
    
    try:
        if os.path.exists("bot.log"):
            with open("bot.log", "r") as f:
                logs = f.readlines()
                st.text_area("bot.log (last 20 lines)", value="".join(logs[-20:]), height=200, disabled=True)
    except Exception as e:
        st.warning(f"Could not read logs: {e}")
    
    try:
        if os.path.exists("order_events.csv"):
            with open("order_events.csv", "r") as f:
                csv_content = f.read()
                st.text_area("order_events.csv (last 2000 chars)", value=csv_content[-2000:], height=150, disabled=True)
    except Exception as e:
        st.warning(f"Could not read CSV log: {e}")

# Footer
st.markdown("---")
st.markdown("""
**⚠️ Risk Disclaimer:**
- Trading on Futures Testnet is for testing purposes only
- Ensure credentials are properly secured in .env file
- Review all orders before submission
- Always practice risk management
""")
