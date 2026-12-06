"""Unit 3: Relations, Functions, Matrices, Hasse Diagrams & Equivalence Partitions Engine."""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple


def analyze_relations_and_functions(
    students: List[Dict[str, Any]],
    books: List[Dict[str, Any]],
    categories: List[Dict[str, Any]],
    borrowings: List[Dict[str, Any]],
    relation_mode: str = "same_department",
    pigeon_students: int | None = None,
    pigeon_resources: int | None = None,
    custom_student_id: int | None = None,
) -> Dict[str, Any]:
    """Compute all Unit 3 discrete structures analyses on live library datasets."""
    # 1. Cartesian Products & Student-Book Borrowing Relation R <= S x B
    student_map = {s["id"]: s for s in students}
    book_map = {b["id"]: b for b in books}

    cartesian_size = len(students) * len(books)
    active_or_all_pairs: List[Dict[str, Any]] = []
    seen_pairs = set()
    for br in borrowings:
        st = student_map.get(br["student_id"])
        bk = book_map.get(br["book_id"])
        if st and bk:
            key = (st["usn"], bk["isbn"])
            if key not in seen_pairs:
                seen_pairs.add(key)
                active_or_all_pairs.append({
                    "student_usn": st["usn"],
                    "student_name": st["name"],
                    "book_isbn": bk["isbn"],
                    "book_title": bk["title"],
                    "status": br["status"],
                })

    # Book-Category relation B x C, Book-Author relation B x A, and Author-Category A x C
    book_category_pairs = [
        {"book_isbn": b["isbn"], "book_title": b["title"], "category_code": b["category_code"]}
        for b in books
    ]
    authors_list = sorted({b["author"] for b in books})
    book_author_pairs = [
        {"book_isbn": b["isbn"], "book_title": b["title"], "author": b["author"]}
        for b in books
    ]
    author_category_pairs = sorted(
        {(b["author"], b["category_code"]) for b in books}
    )

    # 2. Functions: Injective, Surjective, Bijective, Composition & Inverse
    # f: Student USN -> Card ID (Bijective)
    # g: Card ID -> Department (Surjective onto active departments, NOT injective if >=2 students share dept)
    # h: Book ISBN -> Category Code (Surjective onto all categories only if every category has >=1 book)
    usn_to_card = {s["usn"]: s["card_id"] for s in students}
    card_to_usn = {s["card_id"]: s["usn"] for s in students}
    card_to_dept = {s["card_id"]: s["department"] for s in students}

    f_injective = len(set(usn_to_card.values())) == len(usn_to_card)
    f_surjective = len(card_to_usn) == len(students)
    f_bijective = f_injective and f_surjective

    unique_depts = sorted({s["department"] for s in students})
    g_injective = len(set(card_to_dept.values())) == len(card_to_dept)
    g_surjective = set(card_to_dept.values()) == set(unique_depts)

    isbn_to_cat = {b["isbn"]: b["category_code"] for b in books}
    cat_to_section = {c["code"]: c["section"] for c in categories}
    all_cat_codes = {c["code"] for c in categories}
    h_injective = len(set(isbn_to_cat.values())) == len(isbn_to_cat)
    h_surjective = set(isbn_to_cat.values()) == all_cat_codes

    selected_student = student_map.get(custom_student_id) if custom_student_id else (students[0] if students else None)
    composition_demo = None
    if selected_student:
        usn = selected_student["usn"]
        card = usn_to_card[usn]
        dept = card_to_dept[card]
        inv_usn = card_to_usn[card]
        composition_demo = {
            "input_usn": usn,
            "student_name": selected_student["name"],
            "f_usn": card,
            "g_of_f_usn": dept,
            "f_inverse_card": inv_usn,
            "roundtrip_identity_verified": (inv_usn == usn),
            "mapping_list": [
                {
                    "usn": s["usn"],
                    "card_id": usn_to_card[s["usn"]],
                    "department": card_to_dept[usn_to_card[s["usn"]]],
                    "inverse_usn": card_to_usn[usn_to_card[s["usn"]]],
                }
                for s in students
            ],
            "book_mapping_sample": [
                {
                    "isbn": b["isbn"],
                    "title": b["title"],
                    "category": isbn_to_cat[b["isbn"]],
                    "wing_section": cat_to_section.get(isbn_to_cat[b["isbn"]], ""),
                }
                for b in books[:5]
            ],
        }

    # 3. Pigeon-hole Principle
    n_pigeons = pigeon_students if pigeon_students is not None else len(students)
    m_holes = pigeon_resources if pigeon_resources is not None else max(1, len(unique_depts))
    m_holes = max(1, m_holes)
    n_pigeons = max(0, n_pigeons)
    min_per_hole = math.ceil(n_pigeons / m_holes) if n_pigeons > 0 else 0
    guarantee_collision = n_pigeons > m_holes

    # Real library resource collision check: students vs available copies of core books
    total_available = sum(b["available_copies"] for b in books)
    dept_distribution: Dict[str, int] = {}
    for s in students:
        dept_distribution[s["department"]] = dept_distribution.get(s["department"], 0) + 1

    # 4. Zero-One Matrix & Relation Properties on Students S
    labels = [s["usn"] for s in students]
    names = [s["name"] for s in students]
    n = len(students)
    matrix: List[List[int]] = [[0] * n for _ in range(n)]
    relation_edges: List[Dict[str, Any]] = []

    for i in range(n):
        for j in range(n):
            si, sj = students[i], students[j]
            if relation_mode == "same_department":
                rel = si["department"] == sj["department"]
            elif relation_mode == "same_semester":
                rel = si["semester"] == sj["semester"]
            elif relation_mode == "senior_or_equal":
                # Partial order: same person OR strictly lower semester
                rel = (i == j) or (si["semester"] < sj["semester"])
            else:  # borrow_limit_leq: same person OR strictly lower borrow limit
                rel = (i == j) or (si["borrow_limit"] < sj["borrow_limit"])
            if rel:
                matrix[i][j] = 1
                relation_edges.append({"from": labels[i], "to": labels[j]})

    # Compute properties of zero-one matrix
    reflexive = all(matrix[i][i] == 1 for i in range(n))
    symmetric = all(matrix[i][j] == matrix[j][i] for i in range(n) for j in range(n))
    antisymmetric = all(
        not (matrix[i][j] == 1 and matrix[j][i] == 1 and i != j)
        for i in range(n)
        for j in range(n)
    )

    # Boolean matrix product M_R (x) M_R for transitivity check
    squared: List[List[int]] = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            squared[i][j] = 1 if any(matrix[i][k] == 1 and matrix[k][j] == 1 for k in range(n)) else 0

    transitive = all(
        not (squared[i][j] == 1 and matrix[i][j] == 0)
        for i in range(n)
        for j in range(n)
    )

    is_equivalence = reflexive and symmetric and transitive
    is_partial_order = reflexive and antisymmetric and transitive

    # Equivalence classes / Partitions if equivalence relation
    partitions: List[Dict[str, Any]] = []
    if is_equivalence:
        visited = set()
        for i in range(n):
            if i in visited:
                continue
            eq_class = [j for j in range(n) if matrix[i][j] == 1]
            for j in eq_class:
                visited.add(j)
            attr = students[i]["department"] if relation_mode == "same_department" else f"Sem {students[i]['semester']}"
            partitions.append({
                "partition_key": attr,
                "representative": labels[i],
                "members": [{"usn": labels[j], "name": names[j]} for j in eq_class],
            })

    # 5. Hasse Diagram for Category Prerequisite / Access-Tier Partial Order
    cat_codes = [c["code"] for c in categories]
    cat_map = {c["code"]: c for c in categories}
    # Build direct parent->child edges and full transitive closure <=
    children_map: Dict[str, List[str]] = {c["code"]: [] for c in categories}
    for c in categories:
        if c["parent_code"] and c["parent_code"] in children_map:
            children_map[c["parent_code"]].append(c["code"])

    # Compute transitive closure reachability for poset verification
    m_cat = len(cat_codes)
    idx_map = {code: idx for idx, code in enumerate(cat_codes)}
    poset_matrix = [[1 if i == j else 0 for j in range(m_cat)] for i in range(m_cat)]
    for c in categories:
        if c["parent_code"] in idx_map:
            poset_matrix[idx_map[c["parent_code"]]][idx_map[c["code"]]] = 1
    # Floyd-Warshall closure
    for k in range(m_cat):
        for i in range(m_cat):
            for j in range(m_cat):
                if poset_matrix[i][k] and poset_matrix[k][j]:
                    poset_matrix[i][j] = 1

    # Transitive reduction (covering relation) for Hasse Diagram edges
    hasse_edges: List[Dict[str, str]] = []
    for i in range(m_cat):
        for j in range(m_cat):
            if i == j or poset_matrix[i][j] == 0:
                continue
            # Check if there exists intermediate k with i < k < j
            has_intermediate = any(
                k != i and k != j and poset_matrix[i][k] == 1 and poset_matrix[k][j] == 1
                for k in range(m_cat)
            )
            if not has_intermediate:
                hasse_edges.append({"from": cat_codes[i], "to": cat_codes[j]})

    hasse_nodes = [
        {
            "code": c["code"],
            "name": c["name"],
            "tier": c["access_tier"],
            "section": c["section"],
        }
        for c in categories
    ]

    # Priority-Level Partial Order Hasse Diagram (Archive <= Reference <= Standard <= Core <= High-Demand)
    priority_nodes = [
        {"code": "Archive", "name": "Archival Preservation", "tier": 1, "section": "Wing E - Archive"},
        {"code": "Reference", "name": "In-Library Reference", "tier": 2, "section": "Wing C/D"},
        {"code": "Standard", "name": "Standard Circulation", "tier": 3, "section": "General"},
        {"code": "Core", "name": "Core Syllabus Textbook", "tier": 4, "section": "Wing B - Theory"},
        {"code": "High-Demand", "name": "High-Demand Reserve", "tier": 5, "section": "Reserve Desk"},
    ]
    priority_edges = [
        {"from": "Archive", "to": "Reference"},
        {"from": "Reference", "to": "Standard"},
        {"from": "Standard", "to": "Core"},
        {"from": "Core", "to": "High-Demand"},
    ]

    return {
        "cartesian_products": {
            "S_cardinality": len(students),
            "B_cardinality": len(books),
            "A_cardinality": len(authors_list),
            "C_cardinality": len(categories),
            "S_cross_B_size": cartesian_size,
            "B_cross_C_size": len(books) * len(categories),
            "B_cross_A_size": len(books) * len(authors_list),
            "borrowing_relation_R_pairs": active_or_all_pairs,
            "book_category_pairs": book_category_pairs,
            "book_author_pairs": book_author_pairs,
            "author_category_pairs": [{"author": a, "category_code": c} for a, c in author_category_pairs],
        },
        "functions_analysis": {
            "f_student_to_card": {
                "definition": "f: Student(USN) → LibraryCard(ID)",
                "injective": f_injective,
                "surjective": f_surjective,
                "bijective": f_bijective,
                "invertible": f_bijective,
            },
            "g_card_to_dept": {
                "definition": "g: LibraryCard(ID) → Department",
                "injective": g_injective,
                "surjective": g_surjective,
                "bijective": g_injective and g_surjective,
                "invertible": g_injective and g_surjective,
            },
            "h_book_to_category": {
                "definition": "h: Book(ISBN) → Category(Code)",
                "injective": h_injective,
                "surjective": h_surjective,
                "bijective": h_injective and h_surjective,
                "invertible": h_injective and h_surjective,
            },
            "composition_and_inverse": composition_demo,
        },
        "pigeonhole_principle": {
            "pigeons_N": n_pigeons,
            "holes_M": m_holes,
            "min_guaranteed_in_one_hole": min_per_hole,
            "collision_guaranteed": guarantee_collision,
            "statement": (
                f"With N={n_pigeons} students (pigeons) and M={m_holes} resource slots/departments (holes), "
                f"by the Generalized Pigeon-hole Principle at least ⌈{n_pigeons}/{m_holes}⌉ = {min_per_hole} "
                f"students must share the same slot/department."
            ),
            "live_dataset_summary": {
                "total_students": len(students),
                "total_book_copies_available": total_available,
                "department_distribution": dept_distribution,
            },
        },
        "relation_matrix_analysis": {
            "mode": relation_mode,
            "labels": labels,
            "names": names,
            "matrix": matrix,
            "boolean_squared_matrix": squared,
            "edges": relation_edges,
            "properties": {
                "reflexive": reflexive,
                "symmetric": symmetric,
                "antisymmetric": antisymmetric,
                "transitive": transitive,
                "is_equivalence_relation": is_equivalence,
                "is_partial_order": is_partial_order,
            },
            "partitions": partitions,
        },
        "hasse_diagram": {
            "poset_name": "Library Category Access-Tier Partial Order (CAT-GEN ⪯ ... ⪯ CAT-ARC)",
            "nodes": hasse_nodes,
            "covering_edges": hasse_edges,
            "poset_matrix": poset_matrix,
            "category_codes": cat_codes,
        },
        "priority_hasse_diagram": {
            "poset_name": "Book Priority Level Partial Order (Archive ⪯ Reference ⪯ Standard ⪯ Core ⪯ High-Demand)",
            "nodes": priority_nodes,
            "covering_edges": priority_edges,
        },
    }
