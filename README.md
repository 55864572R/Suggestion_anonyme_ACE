# Boîte à suggestions · ACE COP'MONDE (Streamlit)

## Lancer en local
    pip install -r requirements.txt
    streamlit run app.py
Copiez `.streamlit/secrets.toml.example` en `.streamlit/secrets.toml` et choisissez `ADMIN_PASSWORD`.

## Publier gratuitement (Streamlit Community Cloud)
1. Mettez ces fichiers dans un dépôt GitHub.
2. Sur share.streamlit.io : New app → choisissez le dépôt → fichier principal `app.py`.
3. Advanced settings → Secrets : `ADMIN_PASSWORD = "votre-mot-de-passe"`.

⚠️ Les messages sont stockés dans un fichier SQLite local. Sur Streamlit Cloud, ce fichier peut être
réinitialisé lors d'un redéploiement. Pour une conservation durable, utilisez la version React/Vercel
(Redis) ou remplacez SQLite par une base externe gratuite (Supabase, Turso).
