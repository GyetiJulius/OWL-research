import os
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain.chains import RetrievalQA
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import CharacterTextSplitter
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

# --- 1. Setup and Configuration ---
if "GOOGLE_API_KEY" not in os.environ:
    print("Error: GOOGLE_API_KEY environment variable not set.")
    exit()

print("--- Initializing Audit Bot ---")

# --- 2. Load and Process the Policy Document ---
print("Loading policy document...")
loader = TextLoader("./company_policy.txt")
documents = loader.load()

# We split the document into smaller chunks. This is essential for the retriever
# to find the most relevant pieces of text.
text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=0)
texts = text_splitter.split_documents(documents)
print(f"Policy document split into {len(texts)} chunks.")

# --- 3. Create Embeddings and Vector Store ---
print("Creating embeddings and vector store...")
embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=os.getenv("GOOGLE_API_KEY"))

# We create an in-memory FAISS vector store to hold these vectors.
# This store allows for fast similarity searches.
# The retriever will use this to find the most relevant policy sections for a given query.
vector_store = FAISS.from_documents(texts, embeddings)
retriever = vector_store.as_retriever()
print("Vector store created successfully.")

# --- 4. Initialize the LLM and the QA Chain ---
llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", temperature=0, google_api_key=os.getenv("GOOGLE_API_KEY"))

# We create the RetrievalQA chain. This chain does the following:
# 1. Takes the user's query.
# 2. Uses the 'retriever' to fetch the most relevant text chunks from the policy document.
# 3. Puts the query and the retrieved chunks into a prompt.
# 4. Sends the prompt to the LLM (Gemini) to get the final answer.
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",
    retriever=retriever,
    return_source_documents=True
)

# --- 5. Define the Expense to be Audited and Run the Query ---
# This is the specific expense claim we want to check against the policy.
expense_to_audit = """
Expense Report Details:
- Employee: Sarah Jones
- Item: Flight Ticket
- Amount: $1,200
- Class: Business Class
- Description: Flight for client meeting in London. Flight duration was 7 hours.
- Item: Meal
- Amount: $50
- Description: Dinner with client. Included one glass of wine.
"""

# This is the prompt we will send to the QA chain.
# It clearly instructs the LLM on its role, what data to use, and what output to provide.
query = f"""
You are an expert auditor. Your task is to analyze the following expense report and check for any violations based *only* on the provided company policy document.

For each violation you find, you must:
1. Clearly state the violation.
2. Cite the specific rule from the policy that was violated.
3. Provide a recommendation for the expense claim.

Analyze this expense report:
{expense_to_audit}
"""

print("\n--- Running Audit Analysis ---")
result = qa_chain.invoke({"query": query})

# --- 6. Display the Results ---
print("\n--- AUDIT BOT RESULT ---")
print(result["result"])

print("\n--- CITED POLICY SECTIONS ---")
# This shows which chunks of the policy document the retriever found relevant.
for doc in result["source_documents"]:
    print(f"- {doc.page_content[:150]}...")

print("\n--- Audit Complete ---")