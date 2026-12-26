import os, requests, streamlit as st
st.set_page_config(page_title="Alarm Investigation Copilot",page_icon="⚙️",layout="wide")
st.title("⚙️ Alarm Investigation and Procedure Guidance Copilot")
st.caption("Evidence-backed decision support • MCP alarm tools + document RAG")
backend=os.getenv("COPILOT_BACKEND_URL","http://localhost:8080")
with st.sidebar:
    st.subheader("Investigation scope")
    asset=st.text_input("Asset", "Boiler Feed Pump 101")
    days=st.number_input("Lookback (days)",min_value=1,max_value=365,value=90)
    st.info("The assistant retrieves information only. It does not issue plant control commands.")
if "history" not in st.session_state: st.session_state.history=[]
for msg in st.session_state.history:
    with st.chat_message(msg["role"]): st.markdown(msg["content"])
question=st.chat_input("Ask about alarms, recurring patterns, causes or procedures…")
if question:
    conversation_context = st.session_state.history[-8:]
    st.session_state.history.append({"role":"user","content":question})
    with st.chat_message("user"): st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Discovering MCP tools, investigating alarms and retrieving procedures…"):
            try:
                r=requests.post(
                    f"{backend}/api/investigate",
                    json={
                        "question": question,
                        "asset_query": asset,
                        "days": int(days),
                        "context": conversation_context,
                    },
                    timeout=120,
                )
                r.raise_for_status(); data=r.json(); st.markdown(data["answer"])
                c1,c2,c3=st.columns(3)
                c1.metric("High / critical alarms",data.get("alarm_summary",{}).get("alarm_count","—"))
                c2.metric("Avg. acknowledgement delay",f"{data.get('alarm_summary',{}).get('avg_ack_delay','—')} min")
                c3.metric("MCP tool calls",len(data.get("mcp_trace",[])))
                with st.expander("Alarm findings and API recommendations"):
                    st.json({"asset":data.get("asset"),"priority":data.get("priority"),"correlation":data.get("correlation"),"api_recommendations":data.get("api_recommendations"),"alarms":data.get("alarms")})
                with st.expander("MCP execution trace — request and response preview"):
                    for item in data.get("mcp_trace",[]):
                        st.markdown(f"**{item.get('tool')}** · {item.get('status')}")
                        st.code(str(item.get("arguments",{})),language="json")
                        st.caption(item.get("result_preview",item.get("message","")))
                st.subheader("Document evidence")
                if data.get("citations"):
                    for cite in data["citations"]:
                        st.markdown(
                            f"**{cite['source']}** · {cite['section']} · "
                            f"{cite.get('document_type', 'document')} · relevance {cite['score']}"
                        )
                        st.caption(f"Document scope: {cite.get('asset_id', 'GLOBAL')}")
                        st.write(cite["excerpt"])
                else: st.warning("No relevant document evidence found. Recommendations are withheld where procedure evidence is missing.")
                if data.get("warnings"):
                    st.warning("Some optional investigation steps had issues:")
                    for warning in data["warnings"]:
                        st.write(f"- {warning}")
                with st.expander("Answer generation details"):
                    st.json(data.get("answer_generation", {}))
                st.caption(data.get("disclaimer",""))
                st.session_state.history.append({"role":"assistant","content":data["answer"]})
            except requests.RequestException as exc:
                st.error(f"Backend request failed: {exc}")
