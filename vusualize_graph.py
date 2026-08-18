from app.graph.build_graph import build_graph

graph = build_graph()

png_bytes = graph.get_graph().draw_mermaid_png()

with open("graph_diagram.png", "wb") as f:
    f.write(png_bytes)

print("Saved graph_diagram.png — open it to view.")