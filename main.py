import streamlit as st
from streamlit_option_menu import option_menu
from functions import import_graph_func, store_graph_func, visualize_graph_func, create_node, update_node, delete_node
from analysis import analyze_graph_func, impact_analysis_func

st.set_page_config(page_title="PPR Graph Platform", page_icon="🏭", layout="wide")

if "node_list" not in st.session_state:
    st.session_state["node_list"] = []
if "edge_list" not in st.session_state:
    st.session_state["edge_list"] = []
if "graph_dict" not in st.session_state:
    st.session_state["graph_dict"] = {}
if "data_dict" not in st.session_state:
    st.session_state["data_dict"] = {}
if "label_list" not in st.session_state:
    st.session_state["label_list"] = []
if "view_dict" not in st.session_state:
    st.session_state["view_dict"] = {}

tab_list = ["Import", "Create Node", "Delete", "Update Node", "Store & Export", "Visualize", "Analyze", "Impact Analysis"]
icons_list = ["cloud-upload", "plus-circle", "trash", "pencil", "floppy", "diagram-3", "graph-up", "lightning"]

with st.sidebar:
    st.markdown("## 🏭 PPR Graph")
    selected_tab = option_menu(
        "Navigation",
        options=tab_list,
        icons=icons_list,
        menu_icon="list",
        default_index=0,
        styles={
            "nav-link-selected": {"background-color": "#4DABF7"},
        }
    )

    st.divider()
    node_list = st.session_state["node_list"]
    edge_list = st.session_state["edge_list"]
    st.markdown("**Graph Status**")
    c1, c2 = st.columns(2)
    c1.metric("Nodes", len(node_list))
    c2.metric("Edges", len(edge_list))
    if node_list:
        products  = sum(1 for n in node_list if n.get("type") == "product")
        processes = sum(1 for n in node_list if n.get("type") == "process")
        resources = sum(1 for n in node_list if n.get("type") == "resource")
        st.caption(f"🔴 {products} Products · 🔵 {processes} Processes · 🟢 {resources} Resources")
    else:
        st.caption("No graph loaded yet.")

st.title("🏭 PPR Graph Analysis Platform")

if not st.session_state["node_list"]:
    st.info("👋 Welcome! Start by importing **example_ppr.json** via the **Import** tab, or build a graph manually using **Create Node**.")

if selected_tab == "Import":
    st.header("Import Graph Data")
    import_graph_func()
elif selected_tab == "Create Node":
    st.header("Create Node")
    create_node()
elif selected_tab == "Delete":
    st.header("Delete from Graph")
    delete_type = st.selectbox("What do you want to delete?", options=["Node", "View", "Attribute"])
    delete_node(delete_type)
elif selected_tab == "Update Node":
    st.header("Update Node")
    update_node()
elif selected_tab == "Store & Export":
    st.header("Store & Export Graph")
    store_graph_func()
elif selected_tab == "Visualize":
    st.header("Visualize Graph")
    visualize_graph_func()
elif selected_tab == "Analyze":
    st.header("Analyze Graph")
    analyze_graph_func()
elif selected_tab == "Impact Analysis":
    st.header("Impact Analysis")
    impact_analysis_func()
