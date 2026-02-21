# modules/map_handler.py
import folium
from folium.plugins import MarkerCluster
from .image_utils import create_thumbnail

# 定义可用的瓦片图层
TILE_LAYERS = {
    "高德地图": {
        "url": "http://webrd02.is.autonavi.com/appmaptile?lang=zh_cn&style=8&x={x}&y={y}&z={z}",
        "attr": "高德地图",
        "overlay": False
    },
    "高德卫星": {
        "url": "http://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "attr": "高德卫星",
        "overlay": False
    },
    "OpenStreetMap": {
        "url": None,
        "attr": "OpenStreetMap contributors",
        "overlay": False
    },
    "OpenStreetMap黑白": {
        "url": "https://tiles.wmflabs.org/bw-mapnik/{z}/{x}/{y}.png",
        "attr": "OpenStreetMap contributors",
        "overlay": False
    },
    "Stamen Terrain": {
        "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "attr": "Stamen Design",
        "overlay": False
    },
    "Stamen Toner": {
        "url": "https://stamen-tiles-c.a.ssl.fastly.net/toner/{z}/{x}/{y}.png",
        "attr": "Stamen Design",
        "overlay": False
    },
    "CartoDB Positron": {
        "url": "https://cartodb-basemaps-a.global.ssl.fastly.net/light_all/{z}/{x}/{y}.png",
        "attr": "CartoDB",
        "overlay": False
    },
    "CartoDB Voyager": {
        "url": "https://cartodb-basemaps-a.global.ssl.fastly.net/full_all/{z}/{x}/{y}.png",
        "attr": "CartoDB",
        "overlay": False
    }
}

def create_advanced_map(records, center, layer_name="高德地图"):
    """
    创建支持图片标识框和聚合显示图片的地图
    
    参数:
        records: 病害记录列表
        center: 地图中心坐标 [lat, lon]
        layer_name: 瓦片图层名称，默认为"高德地图"
    """
    # 获取对应的图层配置
    layer_config = TILE_LAYERS.get(layer_name, TILE_LAYERS["高德地图"])
    
    # 创建地图对象
    if layer_config["url"]:
        m = folium.Map(
            location=center, 
            zoom_start=12, 
            tiles=layer_config["url"], 
            attr=layer_config["attr"],
            scroll_wheel_zoom=True
        )
    else:
        # 对于 OpenStreetMap 使用默认瓦片
        m = folium.Map(
            location=center, 
            zoom_start=12,
            scroll_wheel_zoom=True
        )
    
    # 定义聚合点的 JS 代码：取组内第一张图并在右下角标数
    icon_create_function = """
    function(cluster) {
        var childCount = cluster.getChildCount();
        // 获取该聚合点下第一个标记的图标 HTML (里面包含图片)
        var firstChild = cluster.getAllChildMarkers()[0];
        var iconHtml = firstChild.options.icon.options.html;
        
        // 在原有图片 HTML 基础上加上角标
        return L.divIcon({ 
            html: iconHtml + '<div style="position:absolute;bottom:-5px;right:-5px;background:red;color:white;border-radius:50%;width:24px;height:24px;display:flex;justify-content:center;align-items:center;border:2px solid white;font-weight:bold;z-index:1000;">' + childCount + '</div>',
            className: 'marker-cluster-custom', 
            iconSize: L.point(60, 60) 
        });
    }
    """

    cluster = MarkerCluster(
        icon_create_function=icon_create_function,
        options={'showCoverageOnHover': False, 'zoomToBoundsOnClick': True}
    ).add_to(m)
    
    for rec in records:
        thumb_b64 = create_thumbnail(rec['img_path'], size=(120, 120))
        
        # 基础略缩图 HTML
        icon_html = f"""
        <div style="position:relative; width:60px; height:60px; border:3px solid white; box-shadow:0 0 10px rgba(0,0,0,0.3); border-radius:8px; background:white;">
            <img src="data:image/jpeg;base64,{thumb_b64}" style="width:100%; height:100%; border-radius:5px; object-fit:cover;">
        </div>
        """
        
        folium.Marker(
            location=[rec['lat'], rec['lon']],
            icon=folium.DivIcon(
                icon_size=(60, 60),
                icon_anchor=(30, 30),
                html=icon_html
            ),
            popup=folium.Popup(f"病害类型: {rec['type']}<br><img src='data:image/jpeg;base64,{thumb_b64}' width='150'>", max_width=200)
        ).add_to(cluster)
        
    return m