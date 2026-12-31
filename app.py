import sqlite3
import html
import time
import random
import re
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

DB_PATH = Path(__file__).parent / "marketplace.db"

st.set_page_config(
    page_title="Smart Marketplace Search and Real Time Analytics System",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------- Styling ---------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #f5f7fb; }
.block-container { padding-top: 1.35rem; padding-bottom: 2.5rem; max-width: 1450px; }
[data-testid="stSidebar"] { background: #101b33; }
[data-testid="stSidebar"] * { color: #edf2ff !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: #b8c5df !important; }
.hero {
  background: linear-gradient(120deg,#14284f 0%,#2456a6 58%,#477ee0 100%);
  padding: 30px 34px; border-radius: 22px; color: white; margin-bottom: 22px;
  box-shadow: 0 12px 30px rgba(31,75,145,.15);
}
.hero h1 { font-family: Manrope,sans-serif; font-size: 30px; font-weight: 800; margin: 0 0 8px 0; color:white; }
.hero p { margin:0; color:#dce8ff; font-size:14px; }
.eyebrow { text-transform:uppercase; letter-spacing:1.8px; font-size:10px; font-weight:700; color:#a9c6ff; margin-bottom:10px; }
.metric-card {
 background:white; border:1px solid #e8edf5; border-radius:17px; padding:18px 20px;
 box-shadow:0 5px 18px rgba(24,45,83,.04); min-height:112px;
}
.metric-label { color:#78859b; font-size:12px; font-weight:600; margin-bottom:9px; }
.metric-value { color:#172642; font-family:Manrope,sans-serif; font-size:27px; font-weight:800; }
.metric-note { color:#19966c; font-size:11px; margin-top:5px; }
.section-title { font-family:Manrope,sans-serif; color:#172642; font-size:20px; font-weight:800; margin:12px 0 4px; }
.section-sub { color:#7d899d; font-size:12px; margin-bottom:14px; }
.product-card {
 background:white; border:1px solid #e8edf5; border-radius:16px; padding:16px;
 height:100%; box-shadow:0 5px 18px rgba(24,45,83,.035);
}
.product-icon { font-size:28px; background:#eef4ff; width:52px; height:52px; display:flex;
 align-items:center; justify-content:center; border-radius:14px; margin-bottom:12px; }
.product-title { font-size:14px; color:#1a2944; font-weight:700; min-height:38px; }
.product-desc { color:#8490a3; font-size:11px; min-height:34px; margin:7px 0; }
.product-price { font-family:Manrope,sans-serif; font-size:20px; font-weight:800; color:#2456a6; }
.pill { display:inline-block; background:#edf8f3; color:#17845f; padding:4px 9px; border-radius:20px; font-size:10px; font-weight:700; }
div[data-testid="stMetric"] { background:white; border:1px solid #e8edf5; padding:14px 16px; border-radius:15px; }
.stButton>button { border-radius:10px; font-weight:600; }
div[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; }
hr { border-color:#e8edf5; }
.small-muted { color:#8290a6; font-size:11px; }
</style>
""", unsafe_allow_html=True)

# --------------------------- Database ---------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS products(
        product_id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT,
        category TEXT, price REAL, stock INTEGER, version INTEGER DEFAULT 1
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS product_versions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, product_id INTEGER, version INTEGER,
        price REAL, stock INTEGER, changed_at TEXT, note TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS events(
        event_id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, event_type TEXT,
        product_id INTEGER, user_id TEXT, latency_ms REAL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS categories(
        category_path TEXT PRIMARY KEY
    )""")
    conn.commit()
    count = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        seed_products(conn)
    event_count = cur.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    if event_count == 0:
        seed_events(conn)
    conn.close()

def seed_products(conn):
    random.seed(42)
    np.random.seed(42)
    brands = ["Acer","HP","Lenovo","Dell","ASUS","Apple","Samsung","Logitech","Sony","Boat"]
    items = [
        ("Laptop","Electronics/Computers/Laptops", "portable computer for study work and programming"),
        ("Monitor","Electronics/Computers/Monitors", "high resolution display for office and gaming"),
        ("Keyboard","Electronics/Accessories/Keyboards", "mechanical wireless keyboard for typing"),
        ("Mouse","Electronics/Accessories/Mice", "wireless ergonomic mouse for productivity"),
        ("Headphones","Electronics/Audio/Headphones", "noise cancelling audio headphones"),
        ("Smartphone","Electronics/Mobiles/Smartphones", "mobile phone with camera and long battery"),
        ("Backpack","Fashion/Bags/Backpacks", "lightweight durable backpack for college"),
        ("Running Shoes","Fashion/Footwear/Sports", "comfortable running shoes for daily training"),
        ("Desk Chair","Home/Furniture/Chairs", "ergonomic adjustable chair for workspace"),
        ("External SSD","Electronics/Storage/SSD", "portable fast storage drive for files"),
    ]
    rows=[]
    for i in range(1,1001):
        kind, cat, desc = random.choice(items)
        brand = random.choice(brands)
        model = random.choice(["Pro","Air","Plus","Max","Lite","Prime","Studio","X"])
        title = f"{brand} {kind} {model} {random.randint(100,999)}"
        price = round(random.uniform(700, 95000), 2)
        if kind == "Laptop": price = round(random.uniform(32000, 98000), 2)
        stock = random.randint(0, 45)
        rows.append((i,title,f"{brand} {desc}. Suitable for everyday use and reliable performance.",cat,price,stock,1))
    conn.executemany("INSERT INTO products VALUES(?,?,?,?,?,?,?)", rows)
    cats = sorted(set(r[3] for r in rows))
    conn.executemany("INSERT OR IGNORE INTO categories VALUES(?)", [(c,) for c in cats])
    conn.commit()

def seed_events(conn):
    random.seed(17)
    products = [r[0] for r in conn.execute("SELECT product_id FROM products").fetchall()]
    now = datetime.now()
    rows=[]
    for i in range(1800):
        ts = now - timedelta(minutes=random.randint(0, 60*24*7))
        rows.append((ts.isoformat(timespec="seconds"), random.choices(
            ["search","view","purchase"], weights=[35,55,10])[0],
            random.choice(products), f"visitor_{random.randint(1,420)}",
            round(random.uniform(8,260),2)))
    conn.executemany("INSERT INTO events(timestamp,event_type,product_id,user_id,latency_ms) VALUES(?,?,?,?,?)", rows)
    conn.commit()

init_db()

def load_products():
    conn=get_conn()
    df=pd.read_sql_query("SELECT * FROM products ORDER BY product_id",conn)
    conn.close()
    return df

def log_event(event_type, product_id=None, latency=0):
    conn=get_conn()
    conn.execute("INSERT INTO events(timestamp,event_type,product_id,user_id,latency_ms) VALUES(?,?,?,?,?)",
                 (datetime.now().isoformat(timespec="seconds"),event_type,product_id,
                  f"visitor_{random.randint(1,420)}",float(latency)))
    conn.commit(); conn.close()

# --------------------------- Algorithms ---------------------------
def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", str(text).lower()))

def keyword_score(query, title, description):
    q=tokenize(query)
    if not q: return 0.0
    title_tokens=tokenize(title); desc_tokens=tokenize(description)
    title_match=len(q & title_tokens)/len(q)
    desc_match=len(q & desc_tokens)/len(q)
    return 0.7*title_match + 0.3*desc_match

def search_products(df, query, max_price, category):
    started=time.perf_counter()
    result=df.copy()
    result=result[(result["price"]<=max_price) & (result["stock"]>=0)]
    if category != "All categories":
        result=result[result["category"]==category]
    if query.strip():
        result["score"]=result.apply(lambda r: keyword_score(query,r["title"],r["description"]),axis=1)
        result=result[result["score"]>0].sort_values(["score","stock"],ascending=[False,False])
    else:
        result["score"]=0.0
        result=result.sort_values("title")
    elapsed=(time.perf_counter()-started)*1000
    return result, elapsed

def title_similarity(a,b):
    aa=tokenize(a); bb=tokenize(b)
    if not aa or not bb: return 0.0
    return len(aa&bb)/len(aa|bb)

# --------------------------- Sidebar ---------------------------
with st.sidebar:
    st.markdown("## 🛍️ Smart Marketplace Search and Real Time Analytics System")
    st.markdown("<p style='font-size:11px;letter-spacing:1.5px;text-transform:uppercase'>Smart commerce intelligence</p>",unsafe_allow_html=True)
    st.divider()
    page=st.radio("WORKSPACE",[
        "Overview","Smart Search","Catalogue Manager","Duplicate Review","Analytics","Algorithm Lab"
    ],label_visibility="visible")
    st.divider()
    st.markdown("**PROJECT STATUS**")
    st.markdown("🟢 Local database connected")
    st.markdown("📦 1,000 seeded products")
    st.markdown("⚡ Algorithm prototype")
    st.divider()
    st.caption("Algorithm Engineering for Data Systems")
    st.caption("Academic prototype · 2026–27")

products=load_products()
categories=["All categories"]+sorted(products["category"].dropna().unique().tolist())

def hero(eyebrow,title,subtitle):
    st.markdown(f"""<div class="hero"><div class="eyebrow">{eyebrow}</div>
    <h1>{title}</h1><p>{subtitle}</p></div>""",unsafe_allow_html=True)

def metric_card(label,value,note):
    st.markdown(f"""<div class="metric-card"><div class="metric-label">{label}</div>
    <div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>""",unsafe_allow_html=True)

# --------------------------- Overview ---------------------------
if page=="Overview":
    hero("MARKETPLACE INTELLIGENCE / OVERVIEW","Find better products. Understand every signal.",
         "A unified workspace for catalogue discovery, inventory intelligence and real-time activity.")
    conn=get_conn()
    ev=pd.read_sql_query("SELECT * FROM events",conn)
    conn.close()
    c1,c2,c3,c4=st.columns(4)
    with c1: metric_card("CATALOGUE PRODUCTS",f"{len(products):,}","Synthetic demo catalogue")
    with c2: metric_card("AVAILABLE UNITS",f"{int(products.stock.sum()):,}","Across all product listings")
    with c3: metric_card("ACTIVITY EVENTS",f"{len(ev):,}","Seeded event stream")
    with c4: metric_card("UNIQUE VISITORS",f"{ev.user_id.nunique():,}","Exact distinct count")
    st.markdown("<div class='section-title'>Marketplace pulse</div><div class='section-sub'>A quick look at catalogue composition and customer activity.</div>",unsafe_allow_html=True)
    left,right=st.columns([1.05,1])
    with left:
        cat=products.groupby("category",as_index=False).size().sort_values("size",ascending=False).head(8)
        fig=px.bar(cat,x="size",y="category",orientation="h",color="size",
                   color_continuous_scale=["#c8d9fb","#2456a6"],labels={"size":"Products","category":""})
        fig.update_layout(height=330,margin=dict(l=5,r=5,t=15,b=5),showlegend=False,
                          coloraxis_showscale=False,paper_bgcolor="white",plot_bgcolor="white",
                          font_color="#53627a")
        st.plotly_chart(fig,use_container_width=True)
    with right:
        by_type=ev.groupby("event_type",as_index=False).size()
        fig=px.pie(by_type,names="event_type",values="size",hole=.62,
                   color_discrete_sequence=["#2456a6","#65a6e8","#36b58a"])
        fig.update_layout(height=330,margin=dict(l=5,r=5,t=15,b=5),paper_bgcolor="white",
                          legend_title_text="",font_color="#53627a")
        st.plotly_chart(fig,use_container_width=True)
    st.markdown("<div class='section-title'>Featured catalogue</div><div class='section-sub'>A sample of products from the local catalogue.</div>",unsafe_allow_html=True)
    featured=products.sort_values("price").head(4)
    cols=st.columns(4)
    icons={"Laptops":"💻","Monitors":"🖥️","Smartphones":"📱","Headphones":"🎧","Backpacks":"🎒","Mice":"🖱️","Keyboards":"⌨️","SSD":"💾"}
    for col,(_,r) in zip(cols,featured.iterrows()):
        kind=r["category"].split("/")[-1]
        with col:
            st.markdown(f"""<div class='product-card'><div class='product-icon'>{icons.get(kind,'📦')}</div>
            <div class='product-title'>{html.escape(str(r['title']))}</div><div class='product-desc'>{html.escape(str(r['description'])[:74])}...</div>
            <div class='product-price'>₹{r['price']:,.0f}</div><div style='margin-top:9px'><span class='pill'>{int(r['stock'])} in stock</span></div></div>""",unsafe_allow_html=True)

# --------------------------- Search ---------------------------
elif page=="Smart Search":
    hero("CUSTOMER EXPERIENCE / DISCOVERY","Search with intent.","Find relevant products using keyword matching, category constraints and a separate price limit.")
    with st.container(border=True):
        qcol,fcol,pcol=st.columns([2.2,1.5,1.2])
        with qcol: query=st.text_input("What are you looking for?",placeholder="e.g. lightweight laptop for programming")
        with fcol: category=st.selectbox("Category",categories)
        with pcol: max_price=st.number_input("Maximum price (₹)",min_value=0,value=60000,step=5000)
        submitted=st.button("🔎  Search marketplace",type="primary",use_container_width=True)
    if submitted or query:
        results,elapsed=search_products(products,query,max_price,category)
        log_event("search",None,elapsed)
        st.markdown(f"**{len(results)} matching products** <span class='small-muted'> · Search completed in {elapsed:.3f} ms</span>",unsafe_allow_html=True)
        if len(results)==0:
            st.info("No products matched. Try a broader keyword, category or price limit.")
        else:
            for start in range(0,min(len(results),24),3):
                cols=st.columns(3)
                for col,(_,r) in zip(cols,results.iloc[start:start+3].iterrows()):
                    kind=r["category"].split("/")[-1]
                    icons={"Laptops":"💻","Monitors":"🖥️","Smartphones":"📱","Headphones":"🎧","Backpacks":"🎒","Mice":"🖱️","Keyboards":"⌨️","SSD":"💾"}
                    with col:
                        st.markdown(f"""<div class='product-card' style='margin-bottom:14px'>
                        <div class='product-icon'>{icons.get(kind,'📦')}</div>
                        <div class='product-title'>{r['title']}</div>
                        <div class='product-desc'>{html.escape(str(r['description'])[:105])}...</div>
                        <div class='product-price'>₹{r['price']:,.0f}</div>
                        <div style='margin-top:9px'><span class='pill'>{int(r['stock'])} units available</span></div>
                        <div class='small-muted' style='margin-top:8px'>Relevance score: {r['score']:.2f} · ID #{int(r['product_id'])}</div>
                        </div>""",unsafe_allow_html=True)
                        if st.button("View product",key=f"view_{int(r['product_id'])}"):
                            log_event("view",int(r["product_id"]),0)
                            st.toast(f"Viewed {r['title']}")
            with st.expander("View result table"):
                st.dataframe(results[["product_id","title","category","price","stock","score"]].head(100),
                             use_container_width=True,hide_index=True)
    else:
        st.info("Try the example query: **lightweight laptop for programming** with a ₹60,000 price limit.")

# --------------------------- Catalogue Manager ---------------------------
elif page=="Catalogue Manager":
    hero("OPERATIONS / CATALOGUE","Keep the catalogue accurate.","Validate listings, update inventory and inspect product version history.")
    tab1,tab2,tab3=st.tabs(["Product catalogue","Update inventory","Version history"])
    with tab1:
        st.caption(f"{len(products):,} product records currently stored")
        st.dataframe(products[["product_id","title","category","price","stock","version"]],
                     use_container_width=True,hide_index=True,height=430)
        with st.expander("Add a new product"):
            with st.form("add_product"):
                title=st.text_input("Product title")
                desc=st.text_area("Description")
                cat=st.selectbox("Category",sorted(products.category.unique()))
                price=st.number_input("Price (₹)",min_value=1.0,value=25000.0)
                stock=st.number_input("Stock",min_value=0,value=10)
                add=st.form_submit_button("Add product",type="primary")
                if add:
                    if not title.strip():
                        st.error("Please enter a product title.")
                    else:
                        conn=get_conn()
                        new_id=conn.execute("SELECT COALESCE(MAX(product_id),0)+1 FROM products").fetchone()[0]
                        conn.execute("INSERT INTO products VALUES(?,?,?,?,?,?,1)",(new_id,title,desc,cat,price,stock))
                        conn.execute("INSERT INTO product_versions(product_id,version,price,stock,changed_at,note) VALUES(?,?,?,?,?,?)",
                                     (new_id,1,price,stock,datetime.now().isoformat(timespec="seconds"),"Initial listing"))
                        conn.commit();conn.close()
                        st.success(f"Product #{new_id} added. Refresh the page to see it.")
    with tab2:
        ids=products.product_id.tolist()
        pid=st.selectbox("Select product ID",ids)
        selected=products[products.product_id==pid].iloc[0]
        st.write(f"**{selected.title}** · Current stock: {int(selected.stock)} · Version {int(selected.version)}")
        with st.form("update_stock"):
            new_stock=st.number_input("New stock quantity",min_value=0,value=int(selected.stock))
            new_price=st.number_input("New price (₹)",min_value=1.0,value=float(selected.price))
            note=st.text_input("Change note",value="Inventory / price update")
            update=st.form_submit_button("Save new version",type="primary")
            if update:
                conn=get_conn()
                new_version=int(selected.version)+1
                conn.execute("UPDATE products SET stock=?,price=?,version=? WHERE product_id=?",
                             (new_stock,new_price,new_version,pid))
                conn.execute("INSERT INTO product_versions(product_id,version,price,stock,changed_at,note) VALUES(?,?,?,?,?,?)",
                             (pid,new_version,new_price,new_stock,datetime.now().isoformat(timespec="seconds"),note))
                conn.commit();conn.close()
                st.success(f"Product #{pid} updated to version {new_version}.")
    with tab3:
        conn=get_conn()
        hist=pd.read_sql_query("SELECT * FROM product_versions ORDER BY changed_at DESC LIMIT 500",conn)
        conn.close()
        if hist.empty: st.info("No changes recorded yet. Update a product to create version history.")
        else: st.dataframe(hist,use_container_width=True,hide_index=True)

# --------------------------- Duplicate Review ---------------------------
elif page=="Duplicate Review":
    hero("DATA QUALITY / LISTING INTEGRITY","Spot listings that look alike.","Generate near-duplicate candidates for human review. Similarity is a signal, not an automatic deletion decision.")
    threshold=st.slider("Candidate similarity threshold",0.2,1.0,0.5,0.05)
    sample=products.head(250)
    if st.button("Find duplicate candidates",type="primary"):
        with st.spinner("Comparing normalized product titles..."):
            rows=[]
            vals=sample[["product_id","title"]].to_records(index=False)
            for i in range(len(vals)):
                for j in range(i+1,len(vals)):
                    score=title_similarity(vals[i][1],vals[j][1])
                    if score>=threshold:
                        rows.append((vals[i][0],vals[i][1],vals[j][0],vals[j][1],score))
            dup=pd.DataFrame(rows,columns=["Product A ID","Product A","Product B ID","Product B","Similarity"])
            st.session_state["duplicate_results"]=dup.sort_values("Similarity",ascending=False) if not dup.empty else dup
    dup=st.session_state.get("duplicate_results")
    if dup is not None:
        if dup.empty: st.success("No candidates found at this threshold in the first 250 products.")
        else:
            st.metric("Potential duplicate pairs",len(dup))
            st.dataframe(dup,use_container_width=True,hide_index=True)
            st.caption("This prototype uses Jaccard similarity over title tokens. Production systems should combine stronger normalization, blocking and human review.")
    else:
        st.info("Select a threshold and click **Find duplicate candidates** to inspect possible matches.")
    st.markdown("**Method used**")
    st.code("Jaccard(A, B) = |tokens(A) ∩ tokens(B)| / |tokens(A) ∪ tokens(B)|",language="text")

# --------------------------- Analytics ---------------------------
elif page=="Analytics":
    hero("INSIGHTS / EVENT STREAM","Understand demand as it happens.","Explore seeded activity, exact visitor totals, recent demand and response-time percentiles.")
    conn=get_conn()
    ev=pd.read_sql_query("SELECT * FROM events ORDER BY timestamp",conn)
    conn.close()
    ev["timestamp"]=pd.to_datetime(ev["timestamp"])
    c1,c2,c3,c4=st.columns(4)
    with c1: st.metric("Total events",f"{len(ev):,}")
    with c2: st.metric("Unique visitors",f"{ev.user_id.nunique():,}")
    with c3: st.metric("Purchases",f"{(ev.event_type=='purchase').sum():,}")
    with c4: st.metric("P95 latency",f"{ev.latency_ms.quantile(.95):.1f} ms")
    l,r=st.columns([1.4,1])
    with l:
        ev["minute"]=ev.timestamp.dt.floor("h")
        trend=ev.groupby(["minute","event_type"],as_index=False).size()
        fig=px.area(trend,x="minute",y="size",color="event_type",
                    color_discrete_sequence=["#2456a6","#36b58a","#f1a64a"],
                    labels={"minute":"Time","size":"Events","event_type":"Activity"})
        fig.update_layout(height=340,margin=dict(l=5,r=5,t=15,b=5),paper_bgcolor="white",plot_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    with r:
        counts=ev.event_type.value_counts().rename_axis("Event").reset_index(name="Count")
        fig=px.pie(counts,names="Event",values="Count",hole=.6,
                   color_discrete_sequence=["#2456a6","#36b58a","#f1a64a"])
        fig.update_layout(height=340,margin=dict(l=5,r=5,t=15,b=5),paper_bgcolor="white")
        st.plotly_chart(fig,use_container_width=True)
    st.markdown("### Most viewed products")
    views=ev[ev.event_type=="view"].groupby("product_id").size().sort_values(ascending=False).head(10)
    top=products[products.product_id.isin(views.index)][["product_id","title","category","price"]].copy()
    top["views"]=top.product_id.map(views)
    st.dataframe(top.sort_values("views",ascending=False),use_container_width=True,hide_index=True)
    st.markdown("### Latency percentiles")
    pct=pd.DataFrame({"Percentile":["P50","P90","P95","P99"],"Latency (ms)":[ev.latency_ms.quantile(x) for x in [.5,.9,.95,.99]]})
    st.dataframe(pct,use_container_width=True,hide_index=True)
    if st.button("Replay 100 new sample events"):
        conn=get_conn()
        ids=products.product_id.tolist()
        rows=[]
        for _ in range(100):
            ts=datetime.now()-timedelta(seconds=random.randint(0,3600))
            rows.append((ts.isoformat(timespec="seconds"),random.choice(["search","view","purchase"]),
                         random.choice(ids),f"visitor_{random.randint(1,500)}",round(random.uniform(5,300),2)))
        conn.executemany("INSERT INTO events(timestamp,event_type,product_id,user_id,latency_ms) VALUES(?,?,?,?,?)",rows)
        conn.commit();conn.close()
        st.success("100 events added. Refresh the page to update analytics.")

# --------------------------- Algorithm Lab ---------------------------
elif page=="Algorithm Lab":
    hero("ENGINEERING / BENCHMARKS","Measure the trade-offs.","Compare a simple baseline with an indexed approach using the same catalogue data.")
    st.markdown("### Range query: linear scan vs sorted binary-search boundaries")
    st.caption("Both methods return the same price-range results. Timings vary by machine and dataset.")
    lo,hi=st.slider("Price range (₹)",0,100000,(20000,60000),1000)
    reps=st.slider("Repeated trials",10,300,100,10)
    arr=products.price.to_numpy()
    sorted_arr=np.sort(arr)
    linear_times=[]; binary_times=[]
    linear_result=None; binary_count=None
    for _ in range(reps):
        t=time.perf_counter()
        linear_result=np.where((arr>=lo)&(arr<=hi))[0]
        linear_times.append((time.perf_counter()-t)*1000)
        t=time.perf_counter()
        left=np.searchsorted(sorted_arr,lo,"left")
        right=np.searchsorted(sorted_arr,hi,"right")
        binary_count=right-left
        binary_times.append((time.perf_counter()-t)*1000)
    result_count=len(linear_result)
    summary=pd.DataFrame({
        "Method":["Linear scan","Sorted binary boundaries"],
        "Median time (ms)":[np.median(linear_times),np.median(binary_times)],
        "Minimum time (ms)":[min(linear_times),min(binary_times)],
        "Result count":[result_count,binary_count],
        "Complexity":["O(n) per query","O(log n) per query after sorting"],
    })
    st.dataframe(summary,use_container_width=True,hide_index=True)
    fig=px.bar(summary,x="Method",y="Median time (ms)",color="Method",
               color_discrete_sequence=["#8bb4f3","#2456a6"],text_auto=".5f")
    fig.update_layout(showlegend=False,height=300,paper_bgcolor="white",plot_bgcolor="white",
                      margin=dict(l=5,r=5,t=15,b=5))
    st.plotly_chart(fig,use_container_width=True)
    st.info("Fair comparison note: sorting is a preprocessing cost. The binary-search method is useful when the sorted index is reused across many queries. For a complete experiment, measure index construction separately and test larger catalogue sizes.")
    st.markdown("### Search ranking trace")
    demo_query=st.text_input("Test a query",value="lightweight laptop programming")
    trace=products.copy()
    trace["keyword_score"]=trace.apply(lambda r:keyword_score(demo_query,r.title,r.description),axis=1)
    trace=trace.sort_values("keyword_score",ascending=False).head(10)
    st.dataframe(trace[["product_id","title","keyword_score","price","stock"]],use_container_width=True,hide_index=True)

st.markdown("<hr><div class='small-muted' style='text-align:center'>Smart Marketplace Search and Real Time Analytics System · Academic local prototype</div>",unsafe_allow_html=True)
