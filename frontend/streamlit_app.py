import requests
import streamlit as st

API = "http://localhost:8000"
st.set_page_config(page_title="EmailOTO", page_icon="✉️", layout="wide")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Unbounded:wght@300;800&display=swap');
.logo {font-family:'Unbounded',sans-serif; font-size:clamp(2rem,6vw,3.6rem);
       font-weight:300; letter-spacing:-.04em; color:#F8EFE7;}
.logo b {font-weight:800; color:#FF7A1A;}
.tag {color:#C9B6A6; margin:0 0 1.5rem;}
.stButton button, .stFormSubmitButton button {border-radius:6px;}
</style>
<div class="logo">Email<b>OTO</b></div>
<p class="tag">Your smart email secretary.</p>""", unsafe_allow_html=True)


def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=200, **kw)
        r.raise_for_status()
        return r.json()
    except requests.HTTPError:
        st.error(f"Request failed: {r.json().get('detail')}")
    except requests.RequestException:
        st.error("Cannot reach the backend. Is uvicorn running?")


def show(a):
    st.subheader(f"{a['category']}, priority {a['priority']}/10")
    st.text(f"Intent: {a['intent']}\n\n{a['summary']}")
    st.markdown("**Action items**")
    st.text("\n".join(f"• {x}" for x in a["action_items"]) or "None")
    st.markdown("**Reply needed**" if a["needs_reply"] else "**No reply needed**")
    st.text(a["reason"])


analyze_tab, inbox_tab, privacy_tab = st.tabs(["Analyze", "Inbox", "Privacy"])

with analyze_tab:
    with st.popover("How do I copy and paste?"):
        st.markdown("""
1. Open the email in Gmail, Outlook or your mail app.
2. To see the sender and recipients, click the small arrow under the sender's name (Gmail), or look at the top of the message.
3. **Computer:** drag over the text, press **Ctrl+C** (Mac: **⌘+C**), click the matching box here, then press **Ctrl+V** (**⌘+V**).
4. **Phone:** press and hold the text, drag the handles, tap **Copy**, then press and hold the box and tap **Paste**.
5. For long threads, paste older messages into **Earlier messages**.
6. Fill every box marked *, then press **Analyze email**.""")

    with st.form("email"):
        left, right = st.columns(2)
        data = {
            "sender_email": left.text_input("Sender's email *"),
            "sender_name": right.text_input("Sender's name (optional)"),
            "recipients": left.text_input("To (optional)"),
            "cc": right.text_input("CC (optional)"),
            "date": left.text_input("Date and time (optional)"),
            "attachments": right.text_input("Attachment names (optional)"),
            "subject": st.text_input("Subject *"),
            "body": st.text_area("Email body *", height=220, max_chars=20000),
            "thread": st.text_area("Earlier messages (optional)",
                                   max_chars=40000),
            "your_name": left.text_input("Your name for the sign-off (optional)"),
            "tone": right.selectbox("Reply tone",
                                    ["Formal", "Neutral", "Friendly"]),
        }
        go = st.form_submit_button("Analyze email", type="primary")

    if go:
        st.session_state.pop("result", None)
        if not all(data[k].strip() for k in ("sender_email", "subject", "body")):
            st.warning("Please fill in the sender's email, subject and body.")
        else:
            with st.spinner("Reading your email..."):
                result = call("POST", "/analyze", json=data)
            if result:
                st.session_state.result = result
                st.session_state.run = st.session_state.get("run", 0) + 1

    if a := st.session_state.get("result"):
        show(a)
        if a["needs_reply"] and a["replies"]:
            st.markdown("**Choose how to reply**")
            replies = a["replies"]
            i = st.radio("Reply option", range(len(replies)),
                         format_func=lambda n: replies[n]["label"],
                         horizontal=True, key=f"pick{st.session_state.run}")
            st.code(a["reply_subject"], language=None)
            edited = st.text_area("Edit your reply", replies[i]["text"],
                                  height=220,
                                  key=f"r{st.session_state.run}_{i}")
            st.code(edited, language=None, wrap_lines=True)

with inbox_tab:
    items = call("GET", "/history") or []
    cats = sorted({x["category"] for x in items})
    chosen = st.multiselect("Filter by category", cats)
    if not items:
        st.info("Nothing here yet. Analyze an email to see it ranked.")
    for x in items:
        if not chosen or x["category"] in chosen:
            title = f"{x['priority']}/10, {x['category']}: {x['subject']}"
            with st.expander(title.replace("[", "(").replace("]", ")")):
                st.text(f"From {x['sender']} on {x['created']}")
                show(x)
    if items and st.checkbox("I want to delete all saved results"):
        if st.button("Delete all"):
            call("DELETE", "/history")
            st.session_state.pop("result", None)
            st.rerun()

with privacy_tab:
    st.markdown("""
### Privacy policy
*Last updated: 31 December 2026*

**What you provide.** Only the email details you paste. EmailOTO does not connect to your mailbox.

**AI processing.** The details you submit are sent to NVIDIA's hosted API for analysis, under NVIDIA's terms and privacy policy.

**What we store.** The sender address, subject, analysis (including suggested replies) and time, in a local database on the computer running EmailOTO. The full body is not saved, though the analysis may repeat parts of it.

**Your control.** Delete all saved results from the Inbox tab at any time.

**Sharing and tracking.** We do not sell your data or run analytics. The page loads a font from Google Fonts.

**Please don't paste** passwords, OTPs, bank details, ID numbers or confidential material.

**Check AI output** before relying on it or sending a reply.

**Contact:** [your email address]""")