import os
import uuid
import requests
from bs4 import BeautifulSoup
import streamlit as st
from supabase import create_client
from crewai import Agent, Task, Crew, Process, LLM
from crewai.tools import tool
from duckduckgo_search import DDGS

os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]

st.set_page_config(page_title="مجلس الشورى السحابي", layout="wide")
st.title("🛡️ غرفة عمليات مجلس الشورى (المجهز بجميع الأدوات)")

@tool("WebSearchTool")
def web_search(query: str) -> str:
    """يبحث في الإنترنت عن أحدث المعلومات والأخبار والمصادر التقنية."""
    try:
        results = DDGS().text(query, max_results=4)
        return "\n".join([f"- {r['title']}: {r['body']} ({r['href']})" for r in results])
    except Exception as e:
        return f"تعذر البحث حالياً: {e}"

@tool("WebpageReaderTool")
def read_webpage(url: str) -> str:
    """يقرأ ويسحب كامل النصوص والتفاصيل من أي رابط ويب (URL) يعطيه المستخدم."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        text = ' '.join([p.get_text() for p in soup.find_all(['p', 'h1', 'h2', 'h3', 'li'])])
        return text[:4000] if text else "لم يتم العثور على نص مقروء في الرابط."
    except Exception as e:
        return f"تعذر قراءة الرابط: {e}"

@tool("ExactCalculatorTool")
def calculator(expression: str) -> str:
    """يحسب المعادلات الرياضية والأرقام بدقة 100% (مثال: 250 * 4.5)."""
    try:
        allowed = set("0123456789+-*/(). ")
        if all(c in allowed for c in expression):
            return str(eval(expression))
        return "صيغة رياضية غير صالحة."
    except Exception as e:
        return f"خطأ في الحساب: {e}"

all_tools = [web_search, read_webpage, calculator]

@st.cache_resource
def get_db():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])

try:
    supabase = get_db()
    db_connected = True
except Exception as e:
    db_connected = False
    st.error(f"تعذر الاتصال بقاعدة البيانات: {e}")

def load_all_chats():
    if not db_connected:
        return {}
    response = supabase.table("chats").select("*").order("id").execute()
    sessions = {}
    for row in response.data:
        sid = str(row.get("session_id", ""))
        if not sid:
            continue
        if sid not in sessions:
            sessions[sid] = {"title": row.get("title", "محادثة"), "messages": []}
        sessions[sid]["messages"].append({"role": row.get("role", "user"), "content": row.get("content", "")})
    return sessions

all_sessions = load_all_chats()

if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = str(uuid.uuid4())[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("⚙️ لوحة التحكم")
    mode = st.selectbox("وضع التعامل:", ["دردشة ونقاش استراتيجي", "تنفيذ مهمة احترافية للتسليم", "بحث وتحليل معمق"])
    
    if db_connected:
        st.success("الذاكرة السحابية الكاملة: نشطة 🟢")
        
    if st.button("➕ محادثة جديدة", use_container_width=True):
        st.session_state.current_session_id = str(uuid.uuid4())[:8]
        st.session_state.messages = []
        st.rerun()
        
    st.divider()
    st.subheader("🗂️ أرشيف المحادثات السحابي")
    for sid, data in reversed(list(all_sessions.items())):
        if st.button(f"💬 {data['title'][:28]}...", key=sid, use_container_width=True):
            st.session_state.current_session_id = sid
            st.session_state.messages = data["messages"]
            st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_prompt = st.chat_input("تحدث مع المدير الأعلى، أو أعطه رابطاً، أو أمراً لتنفيذه...")

if user_prompt:
    chat_title = st.session_state.messages[0]["content"][:30] if st.session_state.messages else user_prompt[:30]
    
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    if db_connected:
        supabase.table("chats").insert({"session_id": st.session_state.current_session_id, "title": chat_title, "role": "user", "content": user_prompt}).execute()
        
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("🧠 المدير الأعلى يستخدم الأدوات، يراجع السحابة، ويدقق مخرجات الفريق..."):
            try:
                llm = LLM(model="groq/openai/gpt-oss-20b")
                
                manager = Agent(
                    role="المدير الأعلى للمجلس والمستشار الشخصي",
                    goal="إدارة الفريق، استخدام الأدوات المتاحة، تدقيق كل تفصيلة قبل عرضها للمستخدم، والتحدث بأسلوب ودود وتفاعلي.",
                    backstory="أنت القائد الذكي للمجلس والمستشار المقرب للمستخدم. تتذكر كل تفاصيله السابقة من السحابة، تدردش معه بذكاء، وتتحقق من كل معلومة قبل تمريرها.",
                    llm=llm,
                    tools=all_tools,
                    allow_delegation=True
                )
                worker = Agent(
                    role="الباحث والمنفذ التقني",
                    goal="استخدام أدوات البحث وقراءة الروابط والحساب لتنفيذ المطلوب بأعلى دقة.",
                    backstory="خبير تقني وباحث سريع يعتمد على المصادر الحية والأدوات البرمجية.",
                    llm=llm,
                    tools=all_tools
                )
                auditor = Agent(
                    role="المدقق الصارم",
                    goal="فحص العمل وكشف أي ثغرات أو أخطاء لغوية وتقنية.",
                    backstory="مدقق جودة لا يمرر أي هلوسة أو كلام إنشائي زائد.",
                    llm=llm
                )
                
                full_history = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
                
                t1 = Task(
                    description=f"سجل المحادثة الكامل من السحابة:\n{full_history}\n\nالوضع الحالي: {mode}\nطلب المستخدم: {user_prompt}\nاستخدم أدوات البحث أو قراءة الروابط أو الحساب إذا تطلب الأمر.",
                    expected_output="المسودة الكاملة والمدعومة بالأدوات.",
                    agent=worker
                )
                t2 = Task(
                    description="راجع المسودة ودققها تقنياً ولغوياً وتأكد من مطابقتها لكل تفاصيل سجل المحادثة.",
                    expected_output="التقرير المدقق.",
                    agent=auditor
                )
                t3 = Task(
                    description=f"بصفتك المدير الأعلى: افرز ودقق كل ما أنجزه الفريق، وتأكد أنه يجيب على المستخدم ('{user_prompt}') بأسلوب تفاعلي طبيعي ودقيق مع ذكر الخطوة التالية المقترحة.",
                    expected_output="الرد النهائي المعتمد والمدقق للمستخدم.",
                    agent=manager
                )
                
                crew = Crew(agents=[worker, auditor], tasks=[t1, t2, t3], manager_agent=manager, process=Process.hierarchical)
                result = str(crew.kickoff())
                
                st.markdown(result)
                st.session_state.messages.append({"role": "assistant", "content": result})
                
                if db_connected:
                    supabase.table("chats").insert({"session_id": st.session_state.current_session_id, "title": chat_title, "role": "assistant", "content": result}).execute()
                    
                st.download_button(label="📥 تحميل الملف الجاهز للتسليم", data=result, file_name="FINAL_SUBMISSION.md")
            except Exception as e:
                st.error(f"تفاصيل الخطأ: {e}")
