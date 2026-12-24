import streamlit as st
st.set_page_config(page_title="StockPilot AI Demo", layout="wide")
st.title("StockPilot AI")
st.caption("Streamlit prototype | Synthetic sample data | Resets per session")
st.warning("This prototype is not the original app: 3D warehouse, authentication, PostgreSQL and Gemini RAG are not connected.")
if "inventory" not in st.session_state: st.session_state["inventory"] = [{"SKU": "SP-101", "Product": "Wireless Mouse", "Stock": 24, "Reorder point": 15, "Supplier": "Northstar"}, {"SKU": "SP-102", "Product": "Keyboard", "Stock": 8, "Reorder point": 12, "Supplier": "Northstar"}, {"SKU": "SP-103", "Product": "Monitor", "Stock": 6, "Reorder point": 10, "Supplier": "Vista"}]
if "orders" not in st.session_state: st.session_state["orders"] = []
items = st.session_state["inventory"]
low = [p for p in items if p["Stock"] <= p["Reorder point"]]
a, b, c = st.columns(3)
a.metric("Products", len(items))
b.metric("Units in stock", sum(p["Stock"] for p in items))
c.metric("Low stock", len(low))
st.subheader("Inventory")
st.dataframe(items, hide_index=True, use_container_width=True)
selected = st.selectbox("Product", [p["Product"] for p in items])
idx = next(i for i, p in enumerate(items) if p["Product"] == selected)
delta = st.number_input("Stock adjustment (+ received / - shipped)", value=0, step=1)
if st.button("Apply adjustment"): items[idx]["Stock"] = max(0, items[idx]["Stock"] + int(delta)); st.rerun()
st.subheader("Replenishment suggestions")
st.dataframe([{"Product": p["Product"], "Suggested quantity": max(0, p["Reorder point"] * 2 - p["Stock"]), "Supplier": p["Supplier"]} for p in low], hide_index=True, use_container_width=True)
st.subheader("Purchase orders")
qty = st.number_input("Draft order quantity", min_value=1, value=10, step=1)
if st.button("Create draft order"): st.session_state["orders"].append({"Product": selected, "Quantity": int(qty), "Status": "Draft"}); st.rerun()
st.dataframe(st.session_state["orders"], hide_index=True, use_container_width=True)
st.link_button("Original repository", "https://github.com/meAmanRaj/StockPilotAI")
