import streamlit as st
from crewai import Agent, Task, Crew, Process, LLM

st.set_page_config(page_title="مجلس الشورى السحابي", layout="wide")
st.title("🛡️ غرفة عمليات مجلس الشورى (المدير الأعلى والوكلاء)")

# ضع مفتاح Groq الخاص بك هنا (يبدأ بـ gsk_)
API_KEY = API_KEY = st.secrets["GROQ_API_KEY"]




with st.sidebar:
    st.header("⚙️ إعدادات المجلس")
    task_type = st.selectbox("نوع المهمة:", ["كتابة محتوى / تغريدات Web3", "برمجة وتطوير أكواد", "تحليل تقني شامل"])
    st.success("الحالة: متصل بالسحابة ومستعد لتلقي الأوامر.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_prompt = st.chat_input("اكتب أمرك أو الصق تفاصيل المهمة للمدير الأعلى هنا...")

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("🧠 المدير الأعلى يدير النقاش بين الوكلاء بسرعة البرق..."):
            try:
                llm = LLM(model="groq/llama-3.3-70b-versatile", api_key=API_KEY)
                
                manager = Agent(
                    role="المدير الأعلى للمجلس",
                    goal="فهم أمر المستخدم وتنسيق العمل بين المطور والمدقق لإخراج أفضل نتيجة.",
                    backstory="قائد فريق تقني محترف يلتزم بأوامر المستخدم بدقة.",
                    llm=llm,
                    allow_delegation=True
                )
                worker = Agent(
                    role="المنفذ التقني والمبرمج",
                    goal="تنفيذ المهمة المطلوبة بأعلى جودة.",
                    backstory="خبير في البرمجة والمحتوى التقني.",
                    llm=llm
                )
                auditor = Agent(
                    role="المدقق الصارم",
                    goal="مراجعة الحل وتنسيقه ليكون جاهزاً للتسليم فوراً.",
                    backstory="مدقق جودة يزيل الأخطاء والهلوسة.",
                    llm=llm
                )
                
                t1 = Task(description=f"نفذ هذا الأمر ({task_type}):\n{user_prompt}", expected_output="الحل المبدئي.", agent=worker)
                t2 = Task(description="راجع الحل واكتب النتيجة النهائية الجاهزة للتسليم فقط.", expected_output="النتيجة النهائية.", agent=auditor)
                
                crew = Crew(agents=[worker, auditor], tasks=[t1, t2], manager_agent=manager, process=Process.hierarchical)
                result = str(crew.kickoff())
                
                st.markdown(result)
                st.session_state.messages.append({"role": "assistant", "content": result})
                st.download_button(label="📥 تحميل الملف الجاهز للتسليم", data=result, file_name="FINAL_SUBMISSION.md")
            except Exception as e:
                st.error(f"تفاصيل الخطأ: {e}")
