import streamlit as st
from datetime import datetime
import sqlite3
import io

# --- 1. 데이터베이스 설정 및 함수 ---
DB_FILE = "posts.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT,
            date TEXT,
            image BLOB,
            description TEXT,
            emotions TEXT
        )
    ''')
    conn.commit()
    conn.close()

def add_post(topic, date, image_data, description, emotions):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "INSERT INTO posts (topic, date, image, description, emotions) VALUES (?, ?, ?, ?, ?)",
        (topic, date, image_data, description, emotions)
    )
    conn.commit()
    conn.close()

def get_all_posts():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM posts ORDER BY date DESC, id DESC")
    posts = c.fetchall()
    conn.close()
    return posts

def delete_post(post_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM posts WHERE id = ?", (post_id,))
    conn.commit()
    conn.close()

def update_post(post_id, topic, date, image_data, description, emotions):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    if image_data:
        c.execute(
            "UPDATE posts SET topic=?, date=?, image=?, description=?, emotions=? WHERE id=?",
            (topic, date, image_data, description, emotions, post_id)
        )
    else:
        c.execute(
            "UPDATE posts SET topic=?, date=?, description=?, emotions=? WHERE id=?",
            (topic, date, description, emotions, post_id)
        )
    conn.commit()
    conn.close()

# --- 앱 시작시 데이터베이스 초기화 ---
init_db()

# --- 앱 제목 설정 ---
st.title("🌱 마음 나눔 다이어리")

# --- 상태 초기화 ---
if 'step' not in st.session_state:
    st.session_state.step = "feed" # feed, writing, emotion, editing
if 'editing_post_id' not in st.session_state:
    st.session_state.editing_post_id = None
if 'confirming_delete_id' not in st.session_state:
    st.session_state.confirming_delete_id = None

# --- 사이드바 (새 글 작성 1단계) ---
st.sidebar.header("새 마음 기록하기")
with st.sidebar:
    # 1단계 입력 폼
    topic = st.selectbox("어떤 이야기를 나누고 싶으신가요?", ("오늘의 감사", "요즘 힘든 점", "사소한 행복", "나를 위한 다짐", "자유 주제"), key="topic_input")
    uploaded_image = st.file_uploader("순간을 담은 사진을 올려주세요.", type=['jpg', 'png', 'jpeg'], key="image_input")
    date = st.date_input("언제의 이야기인가요?", datetime.now(), key="date_input")
    description = st.text_area("조금 더 자세한 이야기를 들려주세요.", key="description_input", height=150)

    # 2단계로 넘어가는 버튼
    if st.button("다음 (감정 선택하기)"):
        st.session_state.topic = st.session_state.topic_input
        st.session_state.image = uploaded_image
        st.session_state.date = st.session_state.date_input
        st.session_state.description = st.session_state.description_input
        st.session_state.step = "emotion" # 감정 선택 단계로 변경
        st.rerun()

# --- 글 수정 화면 ---
if st.session_state.step == "editing":
    with st.form(key="edit_form"):
        st.header("마음 기록 수정하기")

        # 기존 데이터 불러오기
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT topic, date, description, emotions FROM posts WHERE id = ?", (st.session_state.editing_post_id,))
        record = c.fetchone()
        conn.close()
        
        default_topic = record[0]
        default_date = datetime.strptime(record[1], '%Y-%m-%d')
        default_description = record[2]
        default_emotions = [e.strip() for e in record[3].split(',')] if record[3] else []

        # 수정용 입력 폼
        topic = st.selectbox("주제", ("오늘의 감사", "요즘 힘든 점", "사소한 행복", "나를 위한 다짐", "자유 주제"), index=["오늘의 감사", "요즘 힘든 점", "사소한 행복", "나를 위한 다짐", "자유 주제"].index(default_topic))
        date = st.date_input("날짜", default_date)
        description = st.text_area("내용", default_description, height=150)
        uploaded_image = st.file_uploader("사진 (수정 시, 새 사진을 올리지 않으면 기존 사진 유지)", type=['jpg', 'png', 'jpeg'])
        emotions = st.multiselect("감정 선택", ["기쁨", "신남", "짜릿함", "자신감", "설렘", "활기참", "평온함", "차분함", "편안함", "감사함", "만족감", "느긋함", "화남", "짜증", "불안", "초조함", "두려움", "역겨움", "슬픔", "외로움", "실망", "무기력함", "우울함", "피곤함"], default=default_emotions)

        if st.form_submit_button("수정 완료"):
            image_data = None
            if uploaded_image:
                image_data = uploaded_image.getvalue()
            
            update_post(st.session_state.editing_post_id, topic, date.strftime('%Y-%m-%d'), image_data, description, ', '.join(emotions))
            st.success("글이 수정되었습니다!")
            st.session_state.step = "feed"
            st.session_state.editing_post_id = None
            st.rerun()

# --- 새 글 작성 2단계 (감정 선택) ---
elif st.session_state.step == "emotion":
    st.header("② 지금 어떤 감정을 느끼시나요?")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🟨 고에너지, 유쾌")
        yellow_emotions = st.multiselect(" ", ["기쁨", "신남", "짜릿함", "자신감", "설렘", "활기참"], key="yellow")
        st.subheader("🟩 저에너지, 유쾌")
        green_emotions = st.multiselect(" ", ["평온함", "차분함", "편안함", "감사함", "만족감", "느긋함"], key="green")
    with col2:
        st.subheader("🟥 고에너지, 불쾌")
        red_emotions = st.multiselect(" ", ["화남", "짜증", "불안", "초조함", "두려움", "역겨움"], key="red")
        st.subheader("🟦 저에너지, 불쾌")
        blue_emotions = st.multiselect(" ", ["슬픔", "외로움", "실망", "무기력함", "우울함", "피곤함"], key="blue")
    
    if st.button("🚀 최종 업로드"):
        selected_emotions = yellow_emotions + green_emotions + red_emotions + blue_emotions
        image_data = None
        if st.session_state.image:
            image_data = st.session_state.image.getvalue()
        
        add_post(st.session_state.topic, st.session_state.date.strftime('%Y-%m-%d'), image_data, st.session_state.description, ', '.join(selected_emotions))
        st.success("✅ 마음 나눔이 성공적으로 기록되었습니다!")
        st.balloons()
        st.session_state.step = "feed"
        st.rerun()

# --- 메인 피드 화면 ---
elif st.session_state.step == "feed":
    st.header("💬 우리들의 이야기")
    st.markdown("---")
    
    posts = get_all_posts()
    if not posts:
        st.info("아직 기록된 마음 나눔이 없어요. 왼쪽 사이드바에서 첫 기록을 남겨보세요!")
    else:
        for post in posts:
            post_id, topic, date, image_data, description, emotions = post
            with st.container(border=True):
                if st.session_state.confirming_delete_id == post_id:
                    st.warning(f"**'{topic}'** 글을 정말로 삭제하시겠습니까?")
                    c1, c2, _ = st.columns([1, 1, 5])
                    if c1.button("예, 삭제합니다", key=f"confirm_delete_{post_id}"):
                        delete_post(post_id)
                        st.session_state.confirming_delete_id = None
                        st.rerun()
                    if c2.button("아니요", key=f"cancel_delete_{post_id}"):
                        st.session_state.confirming_delete_id = None
                        st.rerun()
                else:
                    st.subheader(f"🏷️ {topic}")
                    c1, c2 = st.columns([0.8, 0.2])
                    with c1:
                        if emotions:
                            emotion_tags = [f"`{e.strip()}`" for e in emotions.split(',') if e]
                            st.markdown(" ".join(emotion_tags))
                    with c2:
                        if st.button("수정", key=f"edit_{post_id}"):
                            st.session_state.editing_post_id = post_id
                            st.session_state.step = "editing"
                            st.rerun()
                        if st.button("삭제", key=f"delete_{post_id}"):
                            st.session_state.confirming_delete_id = post_id
                            st.rerun()
                    
                    if image_data:
                        st.image(io.BytesIO(image_data), caption=f"{date}")
                    else:
                        st.caption(f"{date}")
                    
                    with st.expander("자세히 보기"):
                        st.write(description)