from Bio import Entrez
import pandas as pd
import plotly.express as px
from datetime import datetime
# ── 1. Setup ──────────────────────────────────────────────────────────
Entrez.email = "Marius.oelk@gmail.com"
SEARCH_TERM = "testicular torsion"
START_YEAR  = datetime.now().year - 10
END_YEAR    = datetime.now().year
MAX_RESULTS = 5000   # MAX ARTICLES 

# ── 2. SEARCH PUBMED ──────────────────────────────────────────────────────────
def search_pubmed(term, start_year, end_year, max_results):
    print(f"Searching PubMed for: '{term}' ({start_year}–{end_year})...")
# query is just a string variable bellow it shows what it is
    query = f"{term} AND {start_year}[PDAT]:{end_year}[PDAT]"
#Entrez is the pubmed database and esearch is the function to search through it for the query
    handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results)
    record = Entrez.read(handle)
    handle.close()
#pmids is the article number found
    pmids = record["IdList"]
    print(f"Found {len(pmids)} articles.")
    return pmids

# ── 3.ARTICLE DETAILS ──────────────────────────────────────────────────
def fetch_details(pmids):
    print("Fetching article details...")

    ids = ",".join(pmids)
    handle = Entrez.efetch(db="pubmed", id=ids, rettype="xml", retmode="xml")
    records = Entrez.read(handle)
    handle.close()

    articles = []
    for record in records["PubmedArticle"]:
        try:
            article = record["MedlineCitation"]["Article"]

            # Title
            title = str(article.get("ArticleTitle", "N/A"))

            # Publication year
            pub_date = article.get("Journal", {}).get("JournalIssue", {}).get("PubDate", {})
            year = pub_date.get("Year", pub_date.get("MedlineDate", "Unknown"))[:4]

            # Journal name
            journal = str(article.get("Journal", {}).get("Title", "Unknown"))

            # Abstract
            abstract_obj = article.get("Abstract", {})
            abstract_texts = abstract_obj.get("AbstractText", [])
            if isinstance(abstract_texts, list):
                abstract = " ".join([str(t) for t in abstract_texts])
            else:
                abstract = str(abstract_texts)

            # MeSH terms
            mesh_list = record["MedlineCitation"].get("MeshHeadingList", [])
            mesh_terms = [str(m["DescriptorName"]) for m in mesh_list]

            articles.append({
                "title":    title,
                "year":     year,
                "journal":  journal,
                "abstract": abstract,
                "mesh":     ", ".join(mesh_terms),
            })

        except Exception as e:
            print(f"Skipping one record due to error: {e}")
            continue

    print(f"Successfully parsed {len(articles)} articles.")
    return articles


# ── 4. SAVE TO CSV ────────────────────────────────────────────────────────────
def save_to_csv(articles, filename="pubmed_results.csv"):
    df = pd.DataFrame(articles)
    df.to_csv(filename, index=False)
    print(f"Saved to {filename}")
    return df


# ── 5. VISUALISE TRENDS ───────────────────────────────────────────────────────
def plot_trends(df):
    # Filter to valid 4-digit years only
    df = df[df["year"].str.match(r"^\d{4}$", na=False)].copy()
    df["year"] = df["year"].astype(int)

    # Count publications per year
    counts = df.groupby("year").size().reset_index(name="publications")

    fig = px.bar(
        counts,
        x="year",
        y="publications",
        title=f"PubMed publications on '{SEARCH_TERM}' per year ({START_YEAR}–{END_YEAR})",
        labels={"year": "Year", "publications": "Number of publications"},
        color="publications",
        color_continuous_scale="teal",
    )

    fig.update_layout(
        plot_bgcolor="white",
        xaxis=dict(tickmode="linear", dtick=1),
    )

    fig.show()
    print("Chart displayed in your browser.")


# ── 6. RUN EVERYTHING ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    pmids    = search_pubmed(SEARCH_TERM, START_YEAR, END_YEAR, MAX_RESULTS)
    articles = fetch_details(pmids)
    df       = save_to_csv(articles)
    plot_trends(df)