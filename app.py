import streamlit as st
from streamlit_folium import st_folium
import time
from modules.ros_manager import ROSManager
from modules.data_loader import load_disease_records
from modules.map_handler import create_advanced_map
from modules.image_utils import process_ros_image

# --- 1. 配置与状态 ---
st.set_page_config(layout="wide", page_title="道路检测系统")

@st.cache_resource
def get_ros_manager():
    return ROSManager()

ros = get_ros_manager()

# 初始化固定的双路配置
if 'ch1' not in st.session_state:
    st.session_state.ch1 = {"name": "", "type": "sensor_msgs/CompressedImage", "active": False}
if 'ch2' not in st.session_state:
    st.session_state.ch2 = {"name": "", "type": "sensor_msgs/CompressedImage", "active": False}
if 'layout_order' not in st.session_state:
    st.session_state.layout_order = "CH1 | CH2"
if 'layout_ratio' not in st.session_state:
    st.session_state.layout_ratio = "1 : 1"
if 'current_page' not in st.session_state:
    st.session_state.current_page = "MAP"
if 'map_tile_layer' not in st.session_state:
    st.session_state.map_tile_layer = "高德地图"

# --- 2. 样式注入 ---
st.markdown("""
    <style>
    .block-container { padding: 1.5rem 2rem !important; }
    div[data-testid="stSidebar"] button { height: 40px !important; margin-bottom: 8px !important; }
    .video-card { border: 1px solid #ddd; border-radius: 10px; padding: 10px; background: #f9f9f9; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. 侧边栏 ---
with st.sidebar:
    st.title("🛡️ 监控控制台")
    
    if st.button("🗺️ 瓦片地图", width='stretch', type="primary" if st.session_state.current_page == "MAP" else "secondary"):
        st.session_state.current_page = "MAP"; st.rerun()
    if st.button("📹 视频监看", width='stretch', type="primary" if st.session_state.current_page == "VIDEO" else "secondary"):
        st.session_state.current_page = "VIDEO"; st.rerun()

    st.divider()

    if st.session_state.current_page == "MAP":
        st.subheader("⚙️ 地图图层")
        st.session_state.map_tile_layer = st.selectbox(
            "选择地图类型",
            [
                "高德地图",
                "高德卫星",
                "OpenStreetMap",
                "OpenStreetMap黑白",
                "Stamen Terrain",
                "Stamen Toner",
                "CartoDB Positron",
                "CartoDB Voyager"
            ],
            index=0
        )
        st.divider()

    elif st.session_state.current_page == "VIDEO":
        st.subheader("⚙️ 布局调整")
        st.session_state.layout_order = st.selectbox("画面排序", ["CH1 | CH2", "CH2 | CH1"])
        st.session_state.layout_ratio = st.selectbox("画面比例 (宽:窄)", ["1 : 1", "2 : 1", "1 : 2", "3 : 1", "1 : 3"])
        
        st.divider()
        st.subheader("🔗 ROS 连接")
        host = st.text_input("IP 地址", value="192.168.1.151")
        if not ros.is_connected:
            if st.button("🚀 开启系统", width='stretch', type="primary"):
                if ros.connect(host, 9090): st.rerun()
        else:
            if st.button("🛑 关闭系统", width='stretch'):
                ros.disconnect()
                st.session_state.ch1['active'] = False; st.session_state.ch2['active'] = False
                st.rerun()

        if ros.is_connected:
            available_topics = sorted(ros.get_all_topics())
            
            # --- 通道 1 配置 ---
            with st.expander("📺 监控通道 1", expanded=True):
                new_name1 = st.selectbox("话题", available_topics, key="sel_ch1", index=0)
                new_type1 = st.selectbox("类型", ["sensor_msgs/CompressedImage", "sensor_msgs/Image"], key="type_ch1")
                
                c1, c2 = st.columns(2)
                if c1.button("✅ 订阅", key="sub_ch1"):
                    if st.session_state.ch1['active']: ros.unsubscribe_topic(st.session_state.ch1['name'])
                    st.session_state.ch1.update({"name": new_name1, "type": new_type1, "active": True})
                    ros.subscribe(new_name1, new_type1); st.rerun()
                if c2.button("❌ 退订", key="unsub_ch1"):
                    ros.unsubscribe_topic(st.session_state.ch1['name'])
                    st.session_state.ch1['active'] = False; st.rerun()

            # --- 通道 2 配置 ---
            with st.expander("📺 监控通道 2", expanded=True):
                new_name2 = st.selectbox("话题", available_topics, key="sel_ch2", index=0)
                new_type2 = st.selectbox("类型", ["sensor_msgs/CompressedImage", "sensor_msgs/Image"], key="type_ch2")
                
                c1, c2 = st.columns(2)
                if c1.button("✅ 订阅", key="sub_ch2"):
                    if st.session_state.ch2['active']: ros.unsubscribe_topic(st.session_state.ch2['name'])
                    st.session_state.ch2.update({"name": new_name2, "type": new_type2, "active": True})
                    ros.subscribe(new_name2, new_type2); st.rerun()
                if c2.button("❌ 退订", key="unsub_ch2"):
                    ros.unsubscribe_topic(st.session_state.ch2['name'])
                    st.session_state.ch2['active'] = False; st.rerun()

# --- 4. 主界面 ---
if st.session_state.current_page == "MAP":
    st.header("病害地理分布图")
    records = load_disease_records("./data")
    if records:
        m = create_advanced_map(records, [39.9042, 116.4074], st.session_state.map_tile_layer)
        st_folium(m, width="100%", height=800)

elif st.session_state.current_page == "VIDEO":
    st.header("多路视频实时监控")
    
    # 计算比例权重
    r_parts = [int(x.strip()) for x in st.session_state.layout_ratio.split(":")]
    
    # 确定显示顺序
    display_list = [('CH1', st.session_state.ch1), ('CH2', st.session_state.ch2)]
    if st.session_state.layout_order == "CH2 | CH1":
        display_list = [('CH2', st.session_state.ch2), ('CH1', st.session_state.ch1)]
    
    # 创建动态比例列
    cols = st.columns(r_parts)
    placeholders = []

    for i, (label, config) in enumerate(display_list):
        with cols[i]:
            st.markdown(f"**{label}: {config['name'] if config['active'] else '未订阅'}**")
            placeholders.append(st.empty())

    # --- 渲染循环 ---
    while ros.is_connected and st.session_state.current_page == "VIDEO":
        for i, (label, config) in enumerate(display_list):
            if config['active']:
                msg = ros.get_frame(config['name'])
                if msg:
                    frame = process_ros_image(msg)
                    if frame is not None:
                        placeholders[i].image(frame, width='stretch')
                else:
                    placeholders[i].warning(f"等待 {config['name']} 数据...")
            else:
                placeholders[i].info("通道未激活")
        
        time.sleep(0.01)
        