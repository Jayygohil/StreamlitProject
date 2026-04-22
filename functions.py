import streamlit as st
import graphviz
import json
import uuid
import networkx as nx
import pandas as pd
from streamlit_agraph import agraph, Node, Edge, Config

# Shared color palette — used by GraphViz, AGraph and analysis helpers
_GV_COLORS = {
    "product":  {"fill": "#FF6B6B", "font": "white"},
    "process":  {"fill": "#4DABF7", "font": "white"},
    "resource": {"fill": "#69DB7C", "font": "#1a1a1a"},
}
_AG_COLORS = {
    "product":  {"bg": "#FF6B6B", "border": "#c0392b", "shape": "diamond"},
    "process":  {"bg": "#4DABF7", "border": "#1971C2", "shape": "dot"},
    "resource": {"bg": "#69DB7C", "border": "#2f9e44", "shape": "box"},
}
_TYPE_BADGE = {
    "product":  "🔴 Product",
    "process":  "🔵 Process",
    "resource": "🟢 Resource",
}


def import_graph_func():
    st.info("Upload a PPR Graph JSON file. You can use **example_ppr.json** from the project folder as a starting point.")
    uploaded_graph = st.file_uploader("Choose a JSON file", type="json", label_visibility="collapsed")

    if uploaded_graph is None:
        st.caption("No file selected yet.")
        return

    uploaded_graph_dict = json.load(uploaded_graph)
    uploaded_nodes = uploaded_graph_dict.get("nodes", [])
    uploaded_edges = uploaded_graph_dict.get("edges", [])

    products  = sum(1 for n in uploaded_nodes if n.get("type") == "product")
    processes = sum(1 for n in uploaded_nodes if n.get("type") == "process")
    resources = sum(1 for n in uploaded_nodes if n.get("type") == "resource")

    st.markdown("#### File Preview")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Nodes", len(uploaded_nodes))
    c2.metric("🔴 Products",  products)
    c3.metric("🔵 Processes", processes)
    c4.metric("🟢 Resources", resources)
    c5.metric("Edges",        len(uploaded_edges))

    with st.expander("Node list", expanded=False):
        rows = [
            {
                "Name":  n["data"]["label"],
                "Type":  _TYPE_BADGE.get(n.get("type", ""), n.get("type", "?")),
                "Views": ", ".join(n.get("data", {}).get("props", {}).get("views", {}).keys()) or "—",
            }
            for n in uploaded_nodes
        ]
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    st.button(
        "Import Graph",
        width="stretch",
        type="primary",
        key="import_btn",
        on_click=_do_import,
        args=(uploaded_nodes, uploaded_edges),
    )


def _do_import(nodes, edges):
    st.session_state["node_list"] = nodes
    st.session_state["edge_list"] = edges
    st.session_state["graph_dict"] = {"nodes": nodes, "edges": edges}


def store_graph_func():
    node_list = st.session_state["node_list"]
    edge_list = st.session_state["edge_list"]
    graph_dict = {"nodes": node_list, "edges": edge_list}
    st.session_state["graph_dict"] = graph_dict

    if not node_list:
        st.warning("Graph is empty. Import or create nodes first.")
        return

    products  = sum(1 for n in node_list if n.get("type") == "product")
    processes = sum(1 for n in node_list if n.get("type") == "process")
    resources = sum(1 for n in node_list if n.get("type") == "resource")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Nodes", len(node_list))
    c2.metric("🔴 Products",  products)
    c3.metric("🔵 Processes", processes)
    c4.metric("🟢 Resources", resources)
    c5.metric("Edges",        len(edge_list))

    st.markdown("#### Node Summary")
    for ntype in ("product", "process", "resource"):
        typed = [n for n in node_list if n.get("type") == ntype]
        if not typed:
            continue
        badge = _TYPE_BADGE[ntype]
        rows = [
            {
                "Name":  n["data"]["label"],
                "Views": ", ".join(n.get("data", {}).get("props", {}).get("views", {}).keys()) or "—",
            }
            for n in typed
        ]
        with st.expander(f"{badge}s — {len(typed)} total", expanded=True):
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

    col_json, col_raw = st.columns(2)
    with col_json:
        with st.expander("Raw Graph JSON", expanded=False):
            st.json(graph_dict)
    with col_raw:
        with st.expander("Node / Edge lists", expanded=False):
            st.json(node_list, expanded=False)
            st.json(edge_list, expanded=False)

    st.download_button(
        label="⬇️  Download Graph JSON",
        data=json.dumps(graph_dict, indent=2),
        file_name="graph.json",
        mime="application/json",
        width="stretch",
        type="primary",
    )


def visualize_graph_func():
    node_list = st.session_state["node_list"]
    edge_list = st.session_state["edge_list"]
    st.session_state["graph_dict"] = {"nodes": node_list, "edges": edge_list}

    if not node_list:
        st.warning("Graph is empty. Import or create nodes first.")
        return

    products  = sum(1 for n in node_list if n.get("type") == "product")
    processes = sum(1 for n in node_list if n.get("type") == "process")
    resources = sum(1 for n in node_list if n.get("type") == "resource")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nodes", len(node_list))
    c2.metric("🔴 Products",  products)
    c3.metric("🔵 Processes", processes)
    c4.metric("🟢 Resources", resources)

    st.markdown(
        "<div style='display:flex;gap:16px;margin:8px 0 18px 0;font-size:13px;'>"
        "<span style='background:#FF6B6B;color:white;padding:3px 12px;border-radius:5px;'>● Product</span>"
        "<span style='background:#4DABF7;color:white;padding:3px 12px;border-radius:5px;'>● Process</span>"
        "<span style='background:#69DB7C;color:#1a1a1a;padding:3px 12px;border-radius:5px;'>● Resource</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    tab_gv, tab_ag = st.tabs(["📊 GraphViz (Static)", "🕸️ Interactive Network"])

    with tab_gv:
        gv = graphviz.Digraph()
        gv.attr(rankdir="LR", bgcolor="#f8f9fa", pad="0.5", splines="curved")
        gv.attr("node", style="filled", fontname="Arial", fontsize="11", margin="0.15,0.1")
        gv.attr("edge", fontname="Arial", fontsize="9", color="#555555")
        for node in node_list:
            cfg = _GV_COLORS.get(node.get("type", ""), {"fill": "#ADB5BD", "font": "#1a1a1a"})
            gv.node(
                node["id"],
                label=node.get("data", {}).get("label", node["id"]),
                fillcolor=cfg["fill"],
                fontcolor=cfg["font"],
            )
        for edge in edge_list:
            gv.edge(edge["source"], edge["target"], label=edge.get("label", ""))
        st.graphviz_chart(gv, width="stretch")

    with tab_ag:
        st.caption("Drag nodes to rearrange · Scroll to zoom · Click a node to highlight its connections")
        ag_nodes, ag_edges = [], []
        for node in node_list:
            cfg = _AG_COLORS.get(node.get("type", ""), {"bg": "#ADB5BD", "border": "#6c757d", "shape": "dot"})
            ag_nodes.append(Node(
                id=node["id"],
                label=node["data"]["label"],
                size=20,
                shape=cfg["shape"],
                color=cfg["bg"],
            ))
        for edge in edge_list:
            ag_edges.append(Edge(
                source=edge["source"],
                target=edge["target"],
                label=edge.get("label", ""),
            ))
        config = Config(
            width="100%",
            height=620,
            directed=True,
            physics=True,
            hierarchical=False,
        )
        agraph(nodes=ag_nodes, edges=ag_edges, config=config)


def save_resource_node(label_name, type_name, view_name, attribute_name, attribute_tgt, attribute_min, attribute_max,
                       attribute_unit):
    # Function to save a resource node with attributes
    node_id = str(uuid.uuid4())
    node_dict = {
        "id": node_id,
        "type": type_name,
        "data": {
            "label": label_name,
            "props": {
                "views": {
                    view_name: {
                        "properties": {
                            "name": attribute_name,
                            "target_value": attribute_tgt,
                            "min_value": attribute_min,
                            "max_value": attribute_max,
                            "unit": attribute_unit
                        }
                    }
                }
            }
        }
    }
    if label_name:
        st.session_state["node_list"].append(node_dict)
        st.session_state["label_list"].append(node_dict["data"])
        st.session_state["label_list"].append(node_dict["data"]["props"])
        return node_id
    else:
        st.error("Enter all Fields")


def delete_node(type_name):
    if type_name == "Node":
        options = [node["data"]["label"] for node in st.session_state["node_list"]]
        if not options:
            st.warning("No nodes in graph to delete.")
            return
        label_name = st.selectbox("Select the node to delete", options=options, index=None, placeholder="Select a node")
        if label_name:
            matched = next((n for n in st.session_state["node_list"] if n["data"]["label"] == label_name), None)
            if matched:
                edge_count = sum(
                    1 for e in st.session_state["edge_list"]
                    if e["source"] == matched["id"] or e["target"] == matched["id"]
                )
                st.warning(
                    f"Deleting **{label_name}** will also remove **{edge_count} connected edge(s)**. This cannot be undone."
                )
                badge = _TYPE_BADGE.get(matched.get("type", ""), matched.get("type", ""))
                st.caption(f"Type: {badge}")
        delete_button = st.button("Delete Node", type="primary")
        if delete_button:
            if not label_name:
                st.error("Please select a node first.")
                return
            for node_dict in st.session_state["node_list"]:
                if node_dict["data"]["label"] == label_name:
                    nid = node_dict["id"]
                    st.session_state["edge_list"] = [
                        e for e in st.session_state["edge_list"]
                        if e["source"] != nid and e["target"] != nid
                    ]
                    st.session_state["node_list"].remove(node_dict)
                    st.success(f"Node **{label_name}** and its connections deleted.")
                    return
    elif type_name == "View":
        st.info("View deletion is not supported — edit the JSON file directly to remove a view.")
    elif type_name == "Attribute":
        st.info("Attribute deletion is not supported — edit the JSON file directly to remove an attribute.")


def save_node(label_name, type_name):
    # Function to save a node in the graph
    node_id = str(uuid.uuid4())
    node_dict = {
        "id": node_id,
        "type": type_name,
        "data": {
            "label": label_name
        }
    }
    if label_name:
        st.session_state["node_list"].append(node_dict)
        return node_id
    else:
        st.error("Enter all Fields")


def save_edge(node1_id, node2_id):
    # Function to save an edge between nodes in the graph
    node_list = st.session_state["node_list"]
    node1_type = next((node["type"] for node in node_list if node["id"] == node1_id), None)
    node2_type = next((node["type"] for node in node_list if node["id"] == node2_id), None)

    if node1_type == "process" and node2_type == "product":
        label = "Input for"
    elif node1_type == "product" and node2_type == "process":
        label = "Outputs"
    elif node1_type == "resource" and node2_type == "resource":
        label = "Connected to"
    elif node1_type == "resource" and node2_type == "process":
        label = "Executed by"
    else:
        st.error("Invalid combination of node types")
        return

    edge_dict = {
        "id": str(uuid.uuid4()),
        "source": node2_id,
        "target": node1_id,
        "label": label
    }
    st.session_state["edge_list"].append(edge_dict)
    st.success("Data Stored successfully")


def create_node():
    st.markdown(
        "<div style='display:flex;gap:16px;margin-bottom:16px;font-size:13px;'>"
        "<span style='background:#FF6B6B;color:white;padding:3px 12px;border-radius:5px;'>◆ Product</span>"
        "<span style='background:#4DABF7;color:white;padding:3px 12px;border-radius:5px;'>● Process</span>"
        "<span style='background:#69DB7C;color:#1a1a1a;padding:3px 12px;border-radius:5px;'>■ Resource</span>"
        "</div>",
        unsafe_allow_html=True,
    )
    node_label = st.text_input("Node Label", placeholder="e.g. Conveyor Belt 1")
    node_type = st.selectbox(
        "Node Type",
        options=["product", "process", "resource"],
        index=None,
        placeholder="Select the type of node",
        format_func=lambda t: _TYPE_BADGE.get(t, t),
    )
    if node_type == "resource":
        with st.form("Resource Form"):
            node_list = st.session_state["node_list"]
            process_nodes = [node for node in node_list if node["type"] == "process" or node["type"] == "resource"]
            node_id_label_map = {node["id"]: node["data"]["label"] for node in process_nodes}

            node2_sel_id = st.selectbox(
                "Select Connecting Node",
                options=list(node_id_label_map.keys()),
                format_func=lambda id_node: node_id_label_map[id_node],
                key="node2_sel",
                index=None,
                placeholder="Node 2"
            )
            node_view = st.selectbox("Type",
                                     options=[
                                         "Basic engineering view",
                                         "Mechanic view",
                                         "Electric view",
                                         "Automation view",
                                         "Sustainability view"
                                     ]
                                     )
            node_attributes = st.text_input("Enter attribute Name")
            attribute_tgt_value = st.number_input("Target Value")
            attribute_min_value = st.number_input("Min Value")
            attribute_max_value = st.number_input("Max Value")
            attribute_unit = st.text_input("Unit")
            save_node_attributes = st.form_submit_button("Store Attribute", width="stretch", type="primary")
            if save_node_attributes:
                node_id = save_resource_node(node_label, node_type, node_view, node_attributes, attribute_tgt_value,
                                             attribute_min_value, attribute_max_value, attribute_unit)
                if node_id:
                    save_edge(node_id, node2_sel_id)

    if node_type == "process":
        with st.form("Create relation with product"):
            node_list = st.session_state["node_list"]
            product_nodes = [node for node in node_list if node["type"] == "product"]
            node_id_label_map = {node["id"]: node["data"]["label"] for node in product_nodes}

            node2_sel_id = st.selectbox(
                "Select Connecting Node",
                options=list(node_id_label_map.keys()),
                format_func=lambda id_node: node_id_label_map[id_node],
                key="node2_sel",
                index=None,
                placeholder="Node 2"
            )
            save_edge_button = st.form_submit_button("Save Node", type="primary")
            if save_edge_button:
                node1_id = save_node(node_label, node_type)
                if node1_id:
                    save_edge(node1_id, node2_sel_id)

    if node_type == "product":
        with st.form("Create relation with process"):
            node_list = st.session_state["node_list"]
            process_nodes = [node for node in node_list if node["type"] == "process"]
            node_id_label_map = {node["id"]: node["data"]["label"] for node in process_nodes}

            node2_sel_id = st.selectbox(
                "Select Connecting Node",
                options=list(node_id_label_map.keys()),
                format_func=lambda id_node: node_id_label_map[id_node],
                key="node2_sel",
                index=None,
                placeholder="Node 2"
            )
            save_edge_button = st.form_submit_button("Save Node", type="primary")
            if save_edge_button:
                node1_id = save_node(node_label, node_type)
                if node1_id:
                    save_edge(node1_id, node2_sel_id)


def update_node():
    node_list = st.session_state["node_list"]
    if not node_list:
        st.warning("No nodes in graph to update.")
        return

    node_names = [node["data"]["label"] for node in node_list]
    try:
        node_to_update = st.selectbox(
            "Select node to rename",
            options=node_names,
            index=None,
            placeholder="Select a node",
        )
        selected_index = node_names.index(node_to_update)
        matched = node_list[selected_index]
        badge = _TYPE_BADGE.get(matched.get("type", ""), matched.get("type", ""))
        st.caption(f"Type: {badge}")

        new_name = st.text_input("New name", placeholder="Enter the new label")
        update_node_button = st.button("Rename Node", key="update_node_button", width="stretch", type="primary")
        if update_node_button:
            if not new_name.strip():
                st.error("Please enter a new name.")
                return
            node_list[selected_index]["data"]["label"] = new_name
            st.session_state["node_list"] = node_list
            st.success(f"Renamed **{node_to_update}** → **{new_name}**")
    except ValueError:
        st.info("Select a node from the dropdown above.")


def shortest_path(graph: nx.Graph):
    # Create two columns for selecting source and sink nodes
    source_node_col, sink_node_col = st.columns(2)
    # Define the type of node to be selected (in this case, "product")
    node_type = "product"
    # Filter nodes based on the type
    filtered_nodes = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type]
    # Select box for choosing source node
    with source_node_col:
        source_node = st.selectbox(
            "Select Source Node",
            options=filtered_nodes,
            index=None,
            format_func=lambda node: graph.nodes[node].get("data", {}).get("label", node),
            placeholder="Select Source Node"
        )
    # Select box for choosing sink node
    with sink_node_col:
        sink_node = st.selectbox(
            "Select Sink Node",
            options=filtered_nodes,
            index=None,
            format_func=lambda node: graph.nodes[node].get("data", {}).get("label", node),
            placeholder="Select Sink Node"
        )
    # Button to trigger path finding
    find_path_button = st.button('Find the path', type="primary")

    if find_path_button:
        if not (source_node and sink_node):
            st.error("Please select both source and sink nodes")
        elif source_node == sink_node:
            st.error("Please select different Nodes")
        else:
            try:
                shortest_path_for_graph = nx.shortest_path(graph, source_node, sink_node)
                subgraph = graph.subgraph(shortest_path_for_graph)
                path_graph = graphviz.Digraph()
                for node in subgraph.nodes:
                    label = graph.nodes[node].get("data", {}).get("label", node)
                    path_graph.node(str(node), label=label)
                for edge in subgraph.edges:
                    path_graph.edge(str(edge[0]), str(edge[1]))
                st.graphviz_chart(path_graph)
            except nx.NetworkXNoPath:
                st.error("No path exists between the selected nodes")


def extract_properties(node_list, graph: nx.Graph):
    # Define the type of node whose properties need to be extracted (e.g., "resource")
    node_type = "resource"
    # Filter nodes based on the type
    filtered_nodes = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type]
    # Select a node from the filtered list
    selected_node = st.selectbox("Select the resource to find its properties",
                                 options=filtered_nodes,
                                 index=None,
                                 format_func=lambda node_id: graph.nodes[node_id].get("data", {}).get("label", node_id),
                                 placeholder="Select the resource"
                                 )
    # Initialize a list to store the properties
    properties = []
    for node in node_list:
        if node["id"] == selected_node:
            if "data" in node and "props" in node["data"]:
                props = node["data"]["props"]
                for view_name, view in props.get("views", {}).items():
                    props_data = view.get("properties", {})
                    if props_data:
                        st.subheader(view_name)
                        st.write(node["data"]["label"])
                        st.json(props_data)
                        properties.append(props_data)
    return properties


def check_path(graph: nx.Graph):
    # Create two columns for selecting source and sink nodes
    source_node_col, sink_node_col = st.columns(2)
    # Select box for choosing source node
    with source_node_col:
        source_node = st.selectbox(
            "Select Source Node",
            options=graph.nodes,
            index=None,
            format_func=lambda node: graph.nodes[node].get("data", {}).get("label", node),
            placeholder="Select Source Node"
        )
    # Select box for choosing sink node
    with sink_node_col:
        sink_node = st.selectbox(
            "Select Sink Node",
            options=graph.nodes,
            index=None,
            format_func=lambda node: graph.nodes[node].get("data", {}).get("label", node),
            placeholder="Select Sink Node"
        )
    # Check if both source and sink nodes are selected
    if source_node and sink_node:
        # Check if there exists a path between the selected nodes
        if nx.has_path(graph, source_node, sink_node):
            st.success(f"Path exists between provided Nodes.")
        else:
            st.error(f"Path does not exist between provided Nodes.")


def impact_resource_process(graph: nx.Graph):
    # Define the types of nodes to be selected
    node_type_1 = "resource"
    node_type_2 = "process"
    # Filter nodes based on the types
    filtered_nodes_1 = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type_1]
    filtered_nodes_2 = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type_2]

    # Select box for choosing a resource node
    resource_node = st.selectbox("Select the resource",
                                 options=filtered_nodes_1,
                                 index=None,
                                 format_func=lambda node_id1: graph.nodes[node_id1].get("data", {}).get("label",
                                                                                                        node_id1),
                                 placeholder="Select the resource"
                                 )
    # Select box for choosing a process node
    process_node = st.selectbox("Select the process",
                                options=filtered_nodes_2,
                                index=None,
                                format_func=lambda node_id2: graph.nodes[node_id2].get("data", {}).get("label",
                                                                                                       node_id2),
                                placeholder="Select the process"
                                )
    # Select box for choosing the type of impact
    select_impact_type = st.selectbox("Select Impact type",
                                      options=["Carbon Footprint", "Energy Consumption"],
                                      index=None,
                                      placeholder="Select the Impact type"
                                      )

    find_impact_button = st.button("Find Impact", type="primary")
    if find_impact_button:
        if not (process_node and resource_node):
            st.error("Please select both a resource and a process")
        elif not (nx.has_path(graph, process_node, resource_node) and
                  len(nx.shortest_path(graph, process_node, resource_node)) <= 3):
            st.error("Process does not have an impact on Resource")
        else:
            sustainability_view = (graph.nodes[resource_node]
                                   .get("data", {})
                                   .get("props", {})
                                   .get("views", {})
                                   .get("Sustainability view", {}))
            if not sustainability_view:
                st.error("Sustainability view not available for the selected resource")
            else:
                properties = sustainability_view.get("properties", {})
                label = graph.nodes[resource_node].get("data", {}).get("label", resource_node)
                if select_impact_type == "Carbon Footprint":
                    if properties.get("name") == "CO2 Emission":
                        st.success(f"CO2 Emission of {label} is {properties.get('target_value')} kgs")
                    else:
                        st.error("CO2 Emission data not found in Sustainability view")
                elif select_impact_type == "Energy Consumption":
                    if properties.get("name") == "Power Consumption":
                        st.success(f"Energy Consumption of {label} is {properties.get('target_value')} kwh")
                    else:
                        st.error("Power Consumption data not found in Sustainability view")


def impact_process_process(graph: nx.Graph):
    # Define the types of nodes to be selected
    node_type_1 = "process"
    node_type_2 = "process"
    # Filter nodes based on the types
    filtered_nodes_1 = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type_1]
    filtered_nodes_2 = [node for node in graph.nodes if graph.nodes[node].get("type") == node_type_2]

    # Select box for choosing the first process node
    process_node1 = st.selectbox("Select the process 1",
                                 options=filtered_nodes_1,
                                 index=None,
                                 format_func=lambda node_id3: graph.nodes[node_id3].get("data", {}).get("label",
                                                                                                        node_id3),
                                 placeholder="Select the process 1"
                                 )
    # Select box for choosing the second process node
    process_node2 = st.selectbox("Select the process 2",
                                 options=filtered_nodes_2,
                                 index=None,
                                 format_func=lambda node_id4: graph.nodes[node_id4].get("data", {}).get("label",
                                                                                                        node_id4),
                                 placeholder="Select the process 2"
                                 )

    # Button to trigger the impact calculation
    find_impact_button = st.button("Find Impact", type="primary")
    if find_impact_button:
        # Check if both process nodes are selected
        if process_node1 and process_node2:
            # Check if there exists a path from process 1 to process 2
            if nx.has_path(graph, process_node1, process_node2) and len(nx.shortest_path(graph, process_node1,
                                                                                         process_node2)) <= 3:
                st.info(f"Process 1 has an impact on Process 2")
            else:
                st.error(f"Process does not have an impact on selected Process")


def impact_process_product(graph: nx.Graph):
    filtered_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "process"]
    process_node = st.selectbox(
        "Select the process step",
        options=filtered_nodes,
        index=None,
        format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
        placeholder="Select the process"
    )
    find_impact_button = st.button("Find Impact", type="primary")
    if find_impact_button:
        if not process_node:
            st.error("Please select a process")
            return
        proc_label = graph.nodes[process_node].get("data", {}).get("label", process_node)
        direct_products = [n for n in graph.successors(process_node) if graph.nodes[n].get("type") == "product"]
        all_reachable = [n for n in nx.descendants(graph, process_node) if graph.nodes[n].get("type") == "product"]
        indirect = [p for p in all_reachable if p not in direct_products]

        if direct_products:
            st.success(f"**'{proc_label}'** directly outputs:")
            for prod in direct_products:
                st.write(f"- {graph.nodes[prod].get('data', {}).get('label', prod)}")
        if indirect:
            st.info("Transitively impacted products:")
            for prod in indirect:
                path = nx.shortest_path(graph, process_node, prod)
                via = " → ".join(graph.nodes[p].get("data", {}).get("label", p) for p in path[1:-1])
                st.write(f"- {graph.nodes[prod].get('data', {}).get('label', prod)} (via: {via})")
        if not direct_products and not all_reachable:
            st.error(f"No products are impacted by '{proc_label}'")


def impact_product_process(graph: nx.Graph):
    filtered_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "product"]
    selected_product = st.selectbox(
        "Select the input product",
        options=filtered_nodes,
        index=None,
        format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
        placeholder="Select product"
    )
    find_button = st.button("Find Impacted Processes", type="primary")
    if find_button:
        if not selected_product:
            st.error("Please select a product")
            return
        prod_label = graph.nodes[selected_product].get("data", {}).get("label", selected_product)
        direct_processes = [n for n in graph.successors(selected_product) if graph.nodes[n].get("type") == "process"]
        if direct_processes:
            st.success(f"**'{prod_label}'** is input for the following process steps:")
            for proc in direct_processes:
                proc_label = graph.nodes[proc].get("data", {}).get("label", proc)
                path = nx.shortest_path(graph, selected_product, proc)
                st.write(f"- **{proc_label}** (path length: {len(path) - 1})")
            _show_path_graph(graph, direct_processes + [selected_product])
        else:
            st.error(f"No process steps receive '{prod_label}' as input")


def impact_product_product(graph: nx.Graph):
    filtered_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "product"]
    col1, col2 = st.columns(2)
    with col1:
        product_a = st.selectbox(
            "Source Product",
            options=filtered_nodes,
            index=None,
            format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
            placeholder="Select source product"
        )
    with col2:
        product_b = st.selectbox(
            "Target Product",
            options=filtered_nodes,
            index=None,
            format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
            placeholder="Select target product"
        )
    find_button = st.button("Analyze Impact", type="primary")
    if find_button:
        if not (product_a and product_b):
            st.error("Please select both products")
            return
        if product_a == product_b:
            st.error("Please select different products")
            return
        label_a = graph.nodes[product_a].get("data", {}).get("label", product_a)
        label_b = graph.nodes[product_b].get("data", {}).get("label", product_b)
        if nx.has_path(graph, product_a, product_b):
            path = nx.shortest_path(graph, product_a, product_b)
            st.success(f"**'{label_a}'** has an indirect impact on **'{label_b}'** (path length: {len(path) - 1})")
            via = " → ".join(graph.nodes[n].get("data", {}).get("label", n) for n in path)
            st.write(f"Path: {via}")
            _show_path_graph(graph, path)
        else:
            st.error(f"No impact path found between '{label_a}' and '{label_b}'")


def impact_resource_product(graph: nx.Graph):
    filtered_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "resource"]
    selected_resource = st.selectbox(
        "Select the resource",
        options=filtered_nodes,
        index=None,
        format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
        placeholder="Select resource"
    )
    find_button = st.button("Find Impacted Products", type="primary")
    if find_button:
        if not selected_resource:
            st.error("Please select a resource")
            return
        res_label = graph.nodes[selected_resource].get("data", {}).get("label", selected_resource)
        using_processes = [n for n in graph.predecessors(selected_resource) if graph.nodes[n].get("type") == "process"]
        impacted_products = list({
            prod
            for proc in using_processes
            for prod in graph.successors(proc)
            if graph.nodes[prod].get("type") == "product"
        })
        if impacted_products:
            st.success(f"Resource **'{res_label}'** impacts the following products:")
            for prod in impacted_products:
                st.write(f"- {graph.nodes[prod].get('data', {}).get('label', prod)}")
            if using_processes:
                st.info("Via process steps:")
                for proc in using_processes:
                    st.write(f"  - {graph.nodes[proc].get('data', {}).get('label', proc)}")
        else:
            st.error(f"No products are impacted by '{res_label}'")


def dependencies_resources(graph: nx.Graph):
    filtered_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "resource"]
    selected_resource = st.selectbox(
        "Select the resource",
        options=filtered_nodes,
        index=None,
        format_func=lambda n: graph.nodes[n].get("data", {}).get("label", n),
        placeholder="Select resource"
    )
    find_button = st.button("Find Resource Dependencies", type="primary")
    if find_button:
        if not selected_resource:
            st.error("Please select a resource")
            return
        res_label = graph.nodes[selected_resource].get("data", {}).get("label", selected_resource)
        direct = list({
            n for n in list(graph.predecessors(selected_resource)) + list(graph.successors(selected_resource))
            if graph.nodes[n].get("type") == "resource" and n != selected_resource
        })
        using_processes = [n for n in graph.predecessors(selected_resource) if graph.nodes[n].get("type") == "process"]
        shared = list({
            res
            for proc in using_processes
            for res in graph.successors(proc)
            if graph.nodes[res].get("type") == "resource" and res != selected_resource
        })

        if direct:
            st.success(f"Resources directly connected to **'{res_label}'**:")
            for res in direct:
                st.write(f"- {graph.nodes[res].get('data', {}).get('label', res)}")
        if shared:
            st.info(f"Resources sharing process steps with **'{res_label}'**:")
            for res in shared:
                st.write(f"- {graph.nodes[res].get('data', {}).get('label', res)}")
        if not direct and not shared:
            st.error(f"No dependencies found for '{res_label}'")
            return

        all_nodes = list({selected_resource} | set(direct) | set(shared) | set(using_processes))
        dep_graph = graphviz.Digraph()
        color_map = {"product": "red", "process": "blue", "resource": "green"}
        for node in all_nodes:
            lbl = graph.nodes[node].get("data", {}).get("label", node)
            col = color_map.get(graph.nodes[node].get("type", ""), "gray")
            dep_graph.node(str(node), label=lbl, color=col)
        node_set = set(all_nodes)
        for u, v in graph.edges():
            if u in node_set and v in node_set:
                dep_graph.edge(str(u), str(v))
        st.graphviz_chart(dep_graph)


def recurring_components(graph: nx.Graph):
    st.subheader("Recurring Component Patterns")
    resource_nodes = [n for n in graph.nodes if graph.nodes[n].get("type") == "resource"]
    if not resource_nodes:
        st.error("No resource nodes in graph")
        return

    signatures: dict = {}
    for res in resource_nodes:
        in_types = tuple(sorted(graph.nodes[n].get("type", "unknown") for n in graph.predecessors(res)))
        views = tuple(sorted(graph.nodes[res].get("data", {}).get("props", {}).get("views", {}).keys()))
        sig = (in_types, views)
        signatures.setdefault(sig, []).append(res)

    found = False
    for sig, nodes in signatures.items():
        if len(nodes) > 1:
            found = True
            labels = [graph.nodes[n].get("data", {}).get("label", n) for n in nodes]
            st.success(f"Recurring pattern — {len(nodes)} components: **{', '.join(labels)}**")
            in_types, views = sig
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"Predecessor types: {list(in_types) or 'none'}")
            with col2:
                st.write(f"Views: {list(views) or 'none'}")
            st.divider()
    if not found:
        st.info("No recurring structural patterns found. Each resource has a unique connectivity/view signature.")
        st.write("All resource signatures:")
        for sig, nodes in signatures.items():
            lbl = graph.nodes[nodes[0]].get("data", {}).get("label", nodes[0])
            st.write(f"- **{lbl}**: predecessors={list(sig[0])}, views={list(sig[1])}")


def _show_path_graph(graph: nx.Graph, nodes: list):
    color_map = {"product": "red", "process": "blue", "resource": "green"}
    pg = graphviz.Digraph()
    node_set = set(nodes)
    for node in node_set:
        lbl = graph.nodes[node].get("data", {}).get("label", node)
        col = color_map.get(graph.nodes[node].get("type", ""), "gray")
        pg.node(str(node), label=lbl, color=col)
    for u, v in graph.edges():
        if u in node_set and v in node_set:
            pg.edge(str(u), str(v))
    st.graphviz_chart(pg)
