"""Unit 5: Graph Theory Engine.

Includes:
  - Undirected Library Wing/Section & Hub Connectivity Graph
  - Subgraph extraction by wing/cluster
  - Degree sequence, Handshaking Lemma, walks/paths & BFS shortest distances
  - Directed Borrowing / Recommendation Graph (in-degree, out-degree, reachability)
  - Self-complementary graph checker (e.g. P4 / C5 subgraph isomorphism check)
  - Tarjan's algorithm for Blocks (Biconnected Components), Cut-Points, Bridges
  - Block Graph & Cut-Point Graph construction
  - Huffman Prefix Codes for encoding Book ISBN prefixes / Library Messages
"""

from __future__ import annotations

import heapq
from collections import deque
from itertools import permutations
from typing import Any, Dict, List, Set, Tuple


# Default Library Network: 8 vertices designed to exhibit cut-points, bridges, and multiple blocks
DEFAULT_NODES = [
    {"id": "A", "label": "Wing A: Foundations", "x": 110, "y": 130, "cluster": "Core"},
    {"id": "B", "label": "Wing B: Discrete Math", "x": 230, "y": 70, "cluster": "Core"},
    {"id": "C", "label": "Wing C: AI Lab", "x": 230, "y": 190, "cluster": "Core"},
    {"id": "D", "label": "Central Circulation Desk", "x": 360, "y": 130, "cluster": "Hub"},
    {"id": "E", "label": "Wing D: Graph & Systems", "x": 490, "y": 70, "cluster": "Systems"},
    {"id": "F", "label": "Wing E: Research Archive", "x": 490, "y": 190, "cluster": "Systems"},
    {"id": "G", "label": "Digital Kiosk Annex", "x": 620, "y": 130, "cluster": "Systems"},
    {"id": "H", "label": "Rare Vault (Bridge Leaf)", "x": 360, "y": 265, "cluster": "Archive"},
]

DEFAULT_EDGES = [
    ("A", "B"),
    ("B", "C"),
    ("A", "C"),  # Triangle A-B-C (Block 1)
    ("B", "D"),
    ("C", "D"),  # Connects A-B-C-D into a 2-connected block? Wait: A-B-C-D has 2 paths from {B,C} to D so A-B-C-D is one block!
    # Let's make D a clear cut-point between Block(A,B,C,D-?): if only C-D connects {A,B,C} to D, then C and D are cut-points and C-D is a bridge!
]

# Better carefully structured library graph showing:
# Block 1: Triangle A-B-C (connected to D via bridge C-D -> C and D are cut-points, C-D is bridge!)
# Wait: if C-D is a bridge, then {C,D} itself is a K2 block.
# Block 2: {C, D} (bridge)
# Block 3: {D, E, F, G} (cycle D-E-G-F-D with chord E-F) -> D is a cut-point!
# Block 4: {D, H} (bridge D-H -> H is leaf, D is cut-point!)
LIBRARY_EDGES: List[Tuple[str, str]] = [
    ("A", "B"),
    ("B", "C"),
    ("A", "C"),
    ("C", "D"),
    ("D", "E"),
    ("E", "G"),
    ("G", "F"),
    ("F", "D"),
    ("E", "F"),
    ("D", "H"),
]


def _bfs_distances(adj: Dict[str, List[str]], start: str) -> Tuple[Dict[str, int], Dict[str, str | None]]:
    dist: Dict[str, int] = {start: 0}
    parent: Dict[str, str | None] = {start: None}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in sorted(adj[u]):
            if v not in dist:
                dist[v] = dist[u] + 1
                parent[v] = u
                q.append(v)
    return dist, parent


def _reconstruct_path(parent: Dict[str, str | None], target: str) -> List[str]:
    if target not in parent:
        return []
    path = []
    cur: str | None = target
    while cur is not None:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path


def _tarjan_blocks_cutpoints_bridges(
    nodes: List[str], adj: Dict[str, List[str]]
) -> Dict[str, Any]:
    """Compute biconnected components (blocks), articulation points (cut-points), and bridges."""
    disc: Dict[str, int] = {}
    low: Dict[str, int] = {}
    parent: Dict[str, str | None] = {u: None for u in nodes}
    time = 0
    edge_stack: List[Tuple[str, str]] = []
    blocks: List[List[str]] = []
    block_edges: List[List[Tuple[str, str]]] = []
    cut_points: Set[str] = set()
    bridges: List[Tuple[str, str]] = []

    def dfs(u: str) -> None:
        nonlocal time
        time += 1
        disc[u] = low[u] = time
        children = 0

        for v in sorted(adj[u]):
            if v not in disc:
                children += 1
                parent[v] = u
                edge_stack.append((u, v))
                dfs(v)
                low[u] = min(low[u], low[v])

                # Bridge condition
                if low[v] > disc[u]:
                    bridges.append(tuple(sorted((u, v))))

                # Cut-point & Block pop condition
                is_cut = (parent[u] is None and children > 1) or (parent[u] is not None and low[v] >= disc[u])
                if is_cut:
                    cut_points.add(u)

                if low[v] >= disc[u]:
                    comp_edges: List[Tuple[str, str]] = []
                    comp_verts: Set[str] = set()
                    while edge_stack:
                        e = edge_stack.pop()
                        comp_edges.append(e)
                        comp_verts.add(e[0])
                        comp_verts.add(e[1])
                        if e == (u, v) or e == (v, u):
                            break
                    blocks.append(sorted(comp_verts))
                    block_edges.append(comp_edges)
            elif v != parent[u] and disc[v] < disc[u]:
                edge_stack.append((u, v))
                low[u] = min(low[u], disc[v])

    for u in nodes:
        if u not in disc:
            dfs(u)
            if edge_stack:
                comp_edges = []
                comp_verts: Set[str] = set()
                while edge_stack:
                    e = edge_stack.pop()
                    comp_edges.append(e)
                    comp_verts.add(e[0])
                    comp_verts.add(e[1])
                blocks.append(sorted(comp_verts))
                block_edges.append(comp_edges)

    # Construct Block Graph: vertices are blocks B1..Bk; edge between Bi and Bj if they share a cut-point
    block_objs = [
        {"id": f"B{idx + 1}", "vertices": verts, "edge_count": len(block_edges[idx])}
        for idx, verts in enumerate(blocks)
    ]
    block_graph_edges = []
    for i in range(len(blocks)):
        set_i = set(blocks[i])
        for j in range(i + 1, len(blocks)):
            shared = sorted(set_i & set(blocks[j]) & cut_points)
            if shared:
                block_graph_edges.append({
                    "from": f"B{i + 1}",
                    "to": f"B{j + 1}",
                    "shared_cut_points": shared,
                })

    # Construct Cut-Point Graph: vertices are cut-points; edge between c1 and c2 if they belong to the same block
    sorted_cuts = sorted(cut_points)
    cut_graph_edges = []
    for i in range(len(sorted_cuts)):
        for j in range(i + 1, len(sorted_cuts)):
            c1, c2 = sorted_cuts[i], sorted_cuts[j]
            common_blocks = [
                f"B{idx + 1}" for idx, verts in enumerate(blocks) if c1 in verts and c2 in verts
            ]
            if common_blocks:
                cut_graph_edges.append({
                    "from": c1,
                    "to": c2,
                    "shared_blocks": common_blocks,
                })

    return {
        "blocks": block_objs,
        "cut_points": sorted_cuts,
        "bridges": [list(b) for b in sorted(bridges)],
        "block_graph": {"nodes": block_objs, "edges": block_graph_edges},
        "cut_point_graph": {
            "nodes": [{"id": c} for c in sorted_cuts],
            "edges": cut_graph_edges,
        },
    }


def _check_self_complementary(n: int, edges: List[Tuple[str, str]]) -> Dict[str, Any]:
    """Check if an undirected graph on n <= 6 vertices is self-complementary (G isomorphic to G_bar)."""
    verts = sorted({u for e in edges for u in e})
    if len(verts) != n:
        verts = [str(i) for i in range(n)]
    edge_set = {tuple(sorted(e)) for e in edges}
    required_edges = n * (n - 1) / 4.0

    if abs(len(edge_set) - required_edges) > 1e-9:
        return {
            "n": n,
            "edge_count": len(edge_set),
            "required_edges_for_self_comp": required_edges,
            "is_self_complementary": False,
            "reason": f"|E| = {len(edge_set)} ≠ n(n-1)/4 = {required_edges}",
        }

    # Complement edges
    comp_set = set()
    for i in range(n):
        for j in range(i + 1, n):
            pair = tuple(sorted((verts[i], verts[j])))
            if pair not in edge_set:
                comp_set.add(pair)

    isomorphism = None
    if n <= 6:
        for perm in permutations(verts):
            mapping = {verts[i]: perm[i] for i in range(n)}
            mapped_edges = {tuple(sorted((mapping[u], mapping[v]))) for (u, v) in edge_set}
            if mapped_edges == comp_set:
                isomorphism = mapping
                break

    return {
        "n": n,
        "vertices": verts,
        "edges": [list(e) for e in sorted(edge_set)],
        "complement_edges": [list(e) for e in sorted(comp_set)],
        "is_self_complementary": isomorphism is not None,
        "isomorphism_to_complement": isomorphism,
        "reason": "G ≅ Ḡ verified via explicit vertex bijection!" if isomorphism else "No graph isomorphism found.",
    }


def build_huffman_prefix_codes(message: str) -> Dict[str, Any]:
    """Build Huffman prefix-free codes for a library book ID or message string."""
    clean_msg = message.strip() or "CAT-DM-9781260091991"
    freq: Dict[str, int] = {}
    for ch in clean_msg:
        freq[ch] = freq.get(ch, 0) + 1

    if len(freq) == 1:
        ch = next(iter(freq))
        codes = {ch: "0"}
        tree_dict = {"symbol": ch, "freq": freq[ch], "left": None, "right": None}
    else:
        heap: List[Tuple[int, int, Dict[str, Any]]] = []
        uid = 0
        for ch, f in sorted(freq.items()):
            heapq.heappush(heap, (f, uid, {"symbol": ch, "freq": f, "left": None, "right": None}))
            uid += 1
        while len(heap) > 1:
            f1, _, n1 = heapq.heappop(heap)
            f2, _, n2 = heapq.heappop(heap)
            merged = {"symbol": None, "freq": f1 + f2, "left": n1, "right": n2}
            heapq.heappush(heap, (f1 + f2, uid, merged))
            uid += 1
        tree_dict = heap[0][2]
        codes = {}

        def assign(node: Dict[str, Any], prefix: str) -> None:
            if node["symbol"] is not None:
                codes[node["symbol"]] = prefix or "0"
                return
            if node["left"]:
                assign(node["left"], prefix + "0")
            if node["right"]:
                assign(node["right"], prefix + "1")

        assign(tree_dict, "")

    encoded = "".join(codes[ch] for ch in clean_msg)
    # Verify prefix-free property
    code_list = list(codes.values())
    is_prefix_free = True
    for i in range(len(code_list)):
        for j in range(len(code_list)):
            if i != j and code_list[j].startswith(code_list[i]):
                is_prefix_free = False

    # Decode verification using tree traversal
    decoded_chars: List[str] = []
    if len(freq) == 1:
        only_ch = next(iter(freq))
        decoded_chars = [only_ch for _ in encoded]
    else:
        cur = tree_dict
        for bit in encoded:
            cur = cur["left"] if bit == "0" else cur["right"]
            if cur["symbol"] is not None:
                decoded_chars.append(cur["symbol"])
                cur = tree_dict
    decoded = "".join(decoded_chars)

    fixed_bits_per_char = max(1, (len(freq) - 1).bit_length()) if len(freq) > 1 else 1
    fixed_total_bits = len(clean_msg) * fixed_bits_per_char
    ascii_bits = len(clean_msg) * 8
    huffman_bits = len(encoded)

    code_table = [
        {"symbol": ch, "frequency": freq[ch], "code": codes[ch], "length": len(codes[ch])}
        for ch in sorted(codes.keys(), key=lambda k: (len(codes[k]), k))
    ]

    return {
        "input_message": clean_msg,
        "unique_symbols": len(freq),
        "is_prefix_free": is_prefix_free,
        "code_table": code_table,
        "encoded_bitstream": encoded,
        "decoded_message": decoded,
        "roundtrip_verified": (decoded == clean_msg),
        "huffman_total_bits": huffman_bits,
        "fixed_length_bits": fixed_total_bits,
        "ascii_8bit_total_bits": ascii_bits,
        "compression_vs_ascii_pct": round((1.0 - huffman_bits / max(1, ascii_bits)) * 100.0, 2),
        "tree": tree_dict,
    }


def analyze_graph_suite(
    source: str = "A",
    target: str = "G",
    subgraph_cluster: str = "ALL",
    huffman_message: str = "LIB-DM-9781260091991",
    borrowings: List[Dict[str, Any]] | None = None,
    students: List[Dict[str, Any]] | None = None,
    books: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    """Run complete Unit 5 graph theory analysis on library networks."""
    nodes = DEFAULT_NODES
    node_ids = [n["id"] for n in nodes]
    if source not in node_ids:
        source = "A"
    if target not in node_ids:
        target = "G"

    adj: Dict[str, List[str]] = {nid: [] for nid in node_ids}
    for u, v in LIBRARY_EDGES:
        adj[u].append(v)
        adj[v].append(u)

    # Degree sequence & Handshaking Lemma
    degrees = {nid: len(adj[nid]) for nid in node_ids}
    degree_sequence = sorted(degrees.values(), reverse=True)
    sum_degrees = sum(degree_sequence)
    num_edges = len(LIBRARY_EDGES)

    # Shortest path & connectedness via BFS
    dist_map, parent_map = _bfs_distances(adj, source)
    shortest_path = _reconstruct_path(parent_map, target)
    connected = len(dist_map) == len(node_ids)

    # All-pairs shortest distance matrix
    distance_matrix: List[List[int]] = []
    for u in node_ids:
        du, _ = _bfs_distances(adj, u)
        distance_matrix.append([du.get(v, -1) for v in node_ids])

    # Induced subgraph by cluster
    if subgraph_cluster in {"Core", "Systems"}:
        sub_ids = {n["id"] for n in nodes if n["cluster"] == subgraph_cluster or n["id"] == "D"}
    else:
        sub_ids = set(node_ids)
    sub_edges = [[u, v] for (u, v) in LIBRARY_EDGES if u in sub_ids and v in sub_ids]

    # Tarjan's blocks, cut-points, bridges, block graph, cut-point graph
    connectivity_decomp = _tarjan_blocks_cutpoints_bridges(node_ids, adj)

    # Directed Recommendation / Borrowing Graph among Categories
    dir_nodes = ["CAT-GEN", "CAT-DM", "CAT-ALG", "CAT-AI", "CAT-OPT", "CAT-NET", "CAT-ARC"]
    dir_edges = [
        ("CAT-GEN", "CAT-DM"),
        ("CAT-DM", "CAT-ALG"),
        ("CAT-DM", "CAT-AI"),
        ("CAT-ALG", "CAT-NET"),
        ("CAT-AI", "CAT-OPT"),
        ("CAT-OPT", "CAT-ARC"),
        ("CAT-ALG", "CAT-AI"),  # Cross recommendation link
        ("CAT-NET", "CAT-OPT"),
    ]
    in_deg = {u: 0 for u in dir_nodes}
    out_deg = {u: 0 for u in dir_nodes}
    dir_adj: Dict[str, List[str]] = {u: [] for u in dir_nodes}
    for u, v in dir_edges:
        out_deg[u] += 1
        in_deg[v] += 1
        dir_adj[u].append(v)

    dir_dist_from_root, dir_parent = _bfs_distances(dir_adj, "CAT-GEN")
    dir_path_to_arc = _reconstruct_path(dir_parent, "CAT-ARC")

    # Live Bipartite Borrowing & Authorship Graph from SQLite records
    live_students = students or []
    live_books = books or []
    live_borrowings = borrowings or []
    stu_lookup = {s["id"]: s for s in live_students}
    bk_lookup = {b["id"]: b for b in live_books}
    bipartite_edges: List[Dict[str, str]] = []
    stu_deg: Dict[str, int] = {s["usn"]: 0 for s in live_students}
    bk_deg: Dict[str, int] = {b["isbn"]: 0 for b in live_books}
    for br in live_borrowings:
        s = stu_lookup.get(br["student_id"])
        b = bk_lookup.get(br["book_id"])
        if s and b:
            bipartite_edges.append({
                "student_usn": s["usn"],
                "student_name": s["name"],
                "book_isbn": b["isbn"],
                "book_title": b["title"],
                "status": br["status"],
            })
            stu_deg[s["usn"]] = stu_deg.get(s["usn"], 0) + 1
            bk_deg[b["isbn"]] = bk_deg.get(b["isbn"], 0) + 1

    # Self-complementary subgraph check on P4 path A-C-D-H
    p4_edges = [("A", "C"), ("C", "D"), ("D", "H")]
    self_comp = _check_self_complementary(4, p4_edges)

    # Huffman Prefix Code
    huffman = build_huffman_prefix_codes(huffman_message)

    return {
        "undirected_network": {
            "graph_type": "Simple Connected Undirected Graph",
            "nodes": nodes,
            "edges": [list(e) for e in LIBRARY_EDGES],
            "vertex_count": len(node_ids),
            "edge_count": num_edges,
            "degrees": degrees,
            "degree_sequence": degree_sequence,
            "handshaking_lemma": {
                "sum_of_degrees": sum_degrees,
                "two_times_edges": 2 * num_edges,
                "verified": sum_degrees == 2 * num_edges,
            },
            "is_connected": connected,
        },
        "path_and_distances": {
            "source": source,
            "target": target,
            "shortest_path": shortest_path,
            "shortest_distance": dist_map.get(target, -1),
            "sample_walk": [source] + ([adj[source][0], source] if adj[source] else []) + shortest_path[1:],
            "distance_matrix_labels": node_ids,
            "distance_matrix": distance_matrix,
        },
        "induced_subgraph": {
            "cluster": subgraph_cluster,
            "vertices": sorted(sub_ids),
            "edges": sub_edges,
        },
        "biconnectivity": connectivity_decomp,
        "directed_recommendation_graph": {
            "nodes": dir_nodes,
            "edges": [{"from": u, "to": v} for u, v in dir_edges],
            "degrees": [
                {"node": u, "in_degree": in_deg[u], "out_degree": out_deg[u]}
                for u in dir_nodes
            ],
            "sum_in_equals_sum_out": sum(in_deg.values()) == sum(out_deg.values()) == len(dir_edges),
            "directed_path_gen_to_arc": dir_path_to_arc,
            "distance_from_gen": dir_dist_from_root,
        },
        "live_bipartite_borrowing_graph": {
            "graph_type": "Bipartite Graph G = (V_students ∪ V_books, E_borrowings)",
            "student_vertices": len(live_students),
            "book_vertices": len(live_books),
            "edge_count": len(bipartite_edges),
            "edges": bipartite_edges,
            "student_degrees": stu_deg,
            "book_degrees": bk_deg,
        },
        "self_complementary_analysis": self_comp,
        "huffman_prefix_codes": huffman,
    }
