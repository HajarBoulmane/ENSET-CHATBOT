import streamlit as st
import uuid
import json
from datetime import datetime


def initialize_conversations():
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}

    if "active_conversation_id" not in st.session_state:
        create_conversation()


def create_conversation():
    cid = str(uuid.uuid4())

    st.session_state.conversations[cid] = {
        "title": "Nouvelle conversation",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "messages": []
    }

    st.session_state.active_conversation_id = cid
    return cid


def get_active_conversation():
    cid = st.session_state.active_conversation_id
    return st.session_state.conversations.get(cid)


def add_message(role, content):
    conversation = get_active_conversation()

    if conversation is None:
        return

    conversation["messages"].append({
        "role": role,
        "content": content
    })

    if role == "user" and conversation["title"] == "Nouvelle conversation":
        title = content.strip()[:35]
        conversation["title"] = title + ("..." if len(content) > 35 else "")


def delete_conversation(cid):
    if cid in st.session_state.conversations:
        del st.session_state.conversations[cid]

    if not st.session_state.conversations:
        create_conversation()

    elif st.session_state.active_conversation_id == cid:
        st.session_state.active_conversation_id = next(
            iter(st.session_state.conversations)
        )


def export_conversation(cid, format_type):
    conversation = st.session_state.conversations[cid]

    if format_type == "json":
        return json.dumps(
            conversation,
            ensure_ascii=False,
            indent=4
        )

    if format_type == "txt":
        content = f"Conversation : {conversation['title']}\n"
        content += f"Date : {conversation['created_at']}\n"
        content += "=" * 50 + "\n\n"

        for message in conversation["messages"]:
            content += f"{message['role'].upper()} :\n"
            content += message["content"] + "\n\n"

        return content

    raise ValueError("Format non supporté")


# ---------- Sauvegarde sur disque ----------
import os

HISTORY_FILE = "data/conversations/history.json"


def save_conversations():
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(st.session_state.conversations, f, ensure_ascii=False, indent=4)


_init, _create = initialize_conversations, create_conversation
_add, _delete = add_message, delete_conversation


def initialize_conversations():
    if "conversations" not in st.session_state and os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, encoding="utf-8") as f:
            data = json.load(f)
        st.session_state.conversations = data
        if data:
            st.session_state.active_conversation_id = list(data)[-1]
    _init()


def create_conversation():
    cid = _create()
    save_conversations()
    return cid


def add_message(role, content):
    _add(role, content)
    save_conversations()


def delete_conversation(cid):
    _delete(cid)
    save_conversations()
