import streamlit as st
import networkx as nx
from functions import (shortest_path, extract_properties, check_path,
                       impact_resource_process, impact_process_process,
                       impact_process_product, impact_product_process,
                       impact_product_product, impact_resource_product,
                       dependencies_resources, recurring_components)


def _build_graph() -> nx.DiGraph:
    G = nx.DiGraph()
    node_list = st.session_state["node_list"]
    edge_list = st.session_state["edge_list"]
    G.add_nodes_from((node["id"], node) for node in node_list)
    G.add_edges_from((edge["source"], edge["target"], edge) for edge in edge_list)
    st.session_state["graph_dict"] = {"nodes": node_list, "edges": edge_list}
    return G


def analyze_graph_func():
    G = _build_graph()
    node_list = st.session_state["node_list"]

    select_function = st.selectbox(
        label="Select Function",
        options=["Shortest Path", "Reachability", "Extract the properties"],
        index=None,
        placeholder="What do you want to analyze?"
    )

    if select_function == "Shortest Path":
        shortest_path(graph=G)
    elif select_function == "Reachability":
        check_path(graph=G)
    elif select_function == "Extract the properties":
        extract_properties(node_list, graph=G)


def impact_analysis_func():
    G = _build_graph()

    select_function = st.selectbox(
        label="Select Analysis",
        options=[
            "Impact of input product on process step",
            "Impact of process step on output product",
            "Impact of process step on process step",
            "Impact of product on product",
            "Impact of resource on product",
            "Impact of resource on process step",
            "Dependencies between resources",
            "Recurring components",
        ],
        index=None,
        placeholder="What do you want to analyze?"
    )

    if select_function == "Impact of input product on process step":
        impact_product_process(graph=G)
    elif select_function == "Impact of process step on output product":
        impact_process_product(graph=G)
    elif select_function == "Impact of process step on process step":
        impact_process_process(graph=G)
    elif select_function == "Impact of product on product":
        impact_product_product(graph=G)
    elif select_function == "Impact of resource on product":
        impact_resource_product(graph=G)
    elif select_function == "Impact of resource on process step":
        impact_resource_process(graph=G)
    elif select_function == "Dependencies between resources":
        dependencies_resources(graph=G)
    elif select_function == "Recurring components":
        recurring_components(graph=G)
