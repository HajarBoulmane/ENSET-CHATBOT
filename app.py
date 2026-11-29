import streamlit as st
import ollama
import pandas as pd
import json

from modules.conversations import (
    initialize_conversations,
    create_conversation,
    get_active_conversation,
    add_message,
    delete_conversation,
    export_conversation
)

from modules.chat import chat_with_model

from modules.comparison import (
    compare_models,
    run_benchmark,
    save_results
)

from modules.monitoring import get_system_info


# ==========================================
# CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="ENSET LLM Lab",
    page_icon="🤖",
    layout="wide"
)

st.title("🤖 ENSET LLM Lab")
st.caption("Chatbot local | Comparaison | Benchmark | Monitoring")

initialize_conversations()


# ==========================================
# DETECTION DES MODELES
# ==========================================

def get_installed_models():

    try:
        result = ollama.list()
        models = result.models

        names = []

        for model in models:
            if isinstance(model, dict):
                name = model.get("model") or model.get("name")
            else:
                name = getattr(model, "model", None)

            if name:
                names.append(name)

        return names, None

    except Exception as error:
        return [], str(error)


installed_models, ollama_error = get_installed_models()


# ==========================================
# SIDEBAR
# ==========================================

st.sidebar.title("Configuration")

if ollama_error:

    st.sidebar.error(
        "Impossible de contacter Ollama. "
        "Vérifiez que le service est démarré."
    )

    st.sidebar.code("sudo systemctl start ollama")

elif not installed_models:

    st.sidebar.warning("Aucun modèle installé.")

    st.sidebar.code(
        "ollama pull llama3.2:1b\n"
        "ollama pull qwen2.5:0.5b"
    )

else:
    st.sidebar.success(
        f"{len(installed_models)} modèle(s) détecté(s)"
    )


# Modèle par défaut
default_model = (
    0 if installed_models else None
)

selected_model = st.sidebar.selectbox(
    "Modèle pour le chatbot",
    installed_models,
    index=default_model,
    disabled=not installed_models
)


st.sidebar.divider()

st.sidebar.subheader("Paramètres de génération")

temperature = st.sidebar.slider(
    "Température", 0.0, 2.0, 0.7, 0.1
)

top_k = st.sidebar.slider(
    "Top-k", 1, 100, 40
)

top_p = st.sidebar.slider(
    "Top-p", 0.0, 1.0, 0.9, 0.05
)

max_tokens = st.sidebar.slider(
    "Nombre maximal de tokens", 1, 2048, 512
)

options = {
    "temperature": temperature,
    "top_k": top_k,
    "top_p": top_p,
    "num_predict": max_tokens
}


# ==========================================
# NAVIGATION
# ==========================================

mode = st.sidebar.radio(
    "Navigation",
    [
        "Chat",
        "Comparaison des modèles",
        "Benchmark expérimental",
        "Monitoring matériel"
    ]
)


# ==========================================
# MODE 1 : CHAT
# ==========================================

if mode == "Chat":

    st.header("Conversation")

    st.sidebar.divider()
    st.sidebar.subheader("Mes conversations")

    if st.sidebar.button(
        "➕ Nouvelle conversation",
        use_container_width=True
    ):
        create_conversation()
        st.rerun()

    conversation_ids = list(
        st.session_state.conversations.keys()
    )

    active_id = st.session_state.active_conversation_id

    st.sidebar.caption(f"{len(conversation_ids)} conversation(s)")

    for cid in reversed(conversation_ids):
        st.sidebar.button(
            st.session_state.conversations[cid]["title"],
            key=f"conv_{cid}",
            type="primary" if cid == active_id else "secondary",
            use_container_width=True,
            on_click=lambda c=cid: st.session_state.update(active_conversation_id=c)
        )

    selected_id = active_id

    conversation = get_active_conversation()

    if st.sidebar.button(
        "🗑️ Supprimer cette conversation",
        use_container_width=True
    ):

        delete_conversation(selected_id)
        st.rerun()

    st.sidebar.divider()
    st.sidebar.subheader("Exporter")

    txt_data = export_conversation(selected_id, "txt")
    json_data = export_conversation(selected_id, "json")

    st.sidebar.download_button(
        "Télécharger TXT",
        txt_data,
        "conversation.txt",
        "text/plain",
        use_container_width=True
    )

    st.sidebar.download_button(
        "Télécharger JSON",
        json_data,
        "conversation.json",
        "application/json",
        use_container_width=True
    )

    st.subheader(conversation["title"])

    for message in conversation["messages"]:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if "metrics" in conversation:
        st.caption(conversation["metrics"])

    prompt = st.chat_input(
        "Que voulez-vous demander ?",
        disabled=not selected_model
    )

    if prompt:

        add_message("user", prompt)

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            placeholder = st.empty()

            try:

                with st.spinner("Le modèle réfléchit..."):

                    response, metrics = chat_with_model(
                        selected_model,
                        conversation["messages"],
                        options
                    )

                placeholder.markdown(response)

                add_message("assistant", response)

                conversation["metrics"] = (
                    f"Temps : {metrics['response_time_s']} s"
                    f" | Tokens : {metrics['generated_tokens']}"
                    f" | Vitesse : {metrics['tokens_per_second']} tokens/s"
                )
                st.rerun()

            except Exception as error:

                st.error(f"Erreur de génération : {error}")

                # Retirer la question non traitée de l'historique
                conversation["messages"].pop()


# ==========================================
# MODE 2 : COMPARAISON
# ==========================================

elif mode == "Comparaison des modèles":

    st.header("Comparaison de deux modèles")

    st.write(
        "Envoyez la même question aux deux modèles "
        "avec des paramètres identiques."
    )

    if len(installed_models) < 2:

        st.warning(
            "Il faut installer au moins deux modèles Ollama."
        )

    else:

        col1, col2 = st.columns(2)

        with col1:
            model1 = st.selectbox(
                "Premier modèle",
                installed_models,
                index=0,
                key="compare_model1"
            )

        with col2:
            model2 = st.selectbox(
                "Deuxième modèle",
                installed_models,
                index=1,
                key="compare_model2"
            )

        question = st.text_area(
            "Votre question",
            placeholder="Posez la même question aux deux modèles..."
        )

        if st.button("Comparer les modèles", type="primary"):

            if not question.strip():
                st.warning("Veuillez saisir une question.")

            elif model1 == model2:
                st.warning("Sélectionnez deux modèles différents.")

            else:

                try:

                    with st.spinner(
                        "Génération des deux réponses..."
                    ):

                        result = compare_models(
                            model1,
                            model2,
                            question,
                            options
                        )

                    col1, col2 = st.columns(2)

                    with col1:

                        st.subheader(model1)
                        st.markdown(result["response1"])

                        st.subheader("Performances")

                        st.json(result["metrics1"])

                    with col2:

                        st.subheader(model2)
                        st.markdown(result["response2"])

                        st.subheader("Performances")

                        st.json(result["metrics2"])

                    st.subheader("Tableau comparatif")
                    cols = ["model", "response_time_s", "ttft_s", "generated_tokens",
                            "tokens_per_second", "cpu_avg_percent", "ram_avg_percent"]
                    table = pd.DataFrame(
                        [result["metrics1"], result["metrics2"]]
                    )[cols].set_index("model")
                    st.dataframe(table, use_container_width=True)

                    for col in ["response_time_s", "ttft_s", "tokens_per_second"]:
                        st.caption(col)
                        st.bar_chart(table[col])

                    st.success("Comparaison terminée.")

                except Exception as error:

                    st.error(f"Erreur pendant la comparaison : {error}")


# ==========================================
# MODE 3 : BENCHMARK
# ==========================================

elif mode == "Benchmark expérimental":

    st.header("Benchmark expérimental")

    st.write(
        "Évaluation des modèles sur cinq tâches : "
        "explication, raisonnement, code, synthèse et traduction."
    )

    if len(installed_models) < 2:

        st.warning("Installez deux modèles pour réaliser le benchmark.")

    else:

        selected_benchmark_models = st.multiselect(
            "Modèles à tester",
            installed_models,
            default=installed_models[:2]
        )

        st.info(
            "Les modèles seront testés successivement, "
            "avec les mêmes paramètres de génération."
        )

        if st.button("Lancer les 5 expériences", type="primary"):

            if not selected_benchmark_models:

                st.warning("Sélectionnez au moins un modèle.")

            else:

                progress = st.progress(0)
                status = st.empty()

                def update_progress(current, total):
                    progress.progress(current / total)
                    status.write(
                        f"Expérience {current}/{total}"
                    )

                try:

                    with st.spinner("Benchmark en cours..."):

                        dataframe = run_benchmark(
                            selected_benchmark_models,
                            options,
                            update_progress
                        )

                    save_results(dataframe)

                    st.success(
                        "Benchmark terminé. "
                        "Les résultats sont enregistrés."
                    )

                    st.subheader("Résultats expérimentaux")

                    display_columns = [
                        "category",
                        "model",
                        "response_time_s",
                        "ttft_s",
                        "generated_tokens",
                        "tokens_per_second",
                        "cpu_avg_percent",
                        "ram_avg_percent"
                    ]

                    st.dataframe(
                        dataframe[display_columns],
                        use_container_width=True
                    )

                    st.subheader("Temps de réponse")

                    chart = dataframe.pivot(
                        index="category",
                        columns="model",
                        values="response_time_s"
                    )

                    st.bar_chart(chart, stack=False)

                    st.subheader("Vitesse de génération")

                    speed_chart = dataframe.pivot(
                        index="category",
                        columns="model",
                        values="tokens_per_second"
                    )

                    st.bar_chart(speed_chart, stack=False)

                    st.subheader("Réponses générées")

                    for _, row in dataframe.iterrows():

                        with st.expander(
                            f"{row['category']} — {row['model']}"
                        ):

                            st.write(row["question"])
                            st.markdown(row["response"])

                    st.download_button(
                        "Télécharger les résultats CSV",
                        dataframe.to_csv(index=False).encode("utf-8-sig"),
                        "benchmark.csv",
                        "text/csv"
                    )

                except Exception as error:

                    st.error(f"Erreur du benchmark : {error}")


# ==========================================
# MODE 4 : MONITORING
# ==========================================

elif mode == "Monitoring matériel":

    st.header("Surveillance des ressources matérielles")

    if st.button("Actualiser les informations"):

        st.rerun()

    try:

        info = get_system_info()

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Utilisation CPU",
                f"{info['cpu_percent']} %"
            )

        with col2:

            st.metric(
                "Utilisation RAM",
                f"{info['ram_percent']} %"
            )

        with col3:

            st.metric(
                "RAM utilisée",
                f"{info['ram_used_gb']} GB",
                delta=f"sur {info['ram_total_gb']} GB"
            )

        st.progress(info["ram_percent"] / 100)

        st.subheader("GPU")

        gpu = info["gpu"]

        if gpu["available"]:

            st.write(f"GPU : {gpu['name']}")

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    "Utilisation GPU",
                    f"{gpu['utilization']} %"
                )

            with col2:

                st.metric(
                    "Mémoire GPU",
                    f"{gpu['memory_used_mb']} / {gpu['memory_total_mb']} MB"
                )

        else:

            st.info(gpu["message"])

        st.caption(
            "Ces valeurs représentent un instantané des ressources. "
            "Les moyennes et maximums pendant une génération sont "
            "disponibles dans les métriques des réponses."
        )

    except Exception as error:

        st.error(f"Erreur de surveillance : {error}")


# ==========================================
# FOOTER
# ==========================================

st.sidebar.divider()

st.sidebar.caption("ENSET — TP Amélioration des LLMs locaux")
st.sidebar.caption("Python | Streamlit | Ollama")
