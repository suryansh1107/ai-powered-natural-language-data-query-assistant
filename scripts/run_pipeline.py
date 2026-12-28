from app.query_pipeline import answer_business_question

question = "Which 5 product categories generated the highest revenue?"

result = answer_business_question(question)

if result["success"]:
    print("\nPIPELINE: SUCCESS")
    print("\nGenerated SQL:\n")
    print(result["sql"])

    print("\nResults:\n")
    print(result["data"].to_string(index=False))
else:
    print("\nPIPELINE: FAILED")
    print(result["error"])