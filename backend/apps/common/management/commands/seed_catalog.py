"""
Dữ liệu mẫu sát thực tế: địa chỉ thật, mức giá theo thị trường lưu trú ngắn ngày
Việt Nam năm 2026, mô tả chi tiết; ảnh thật lấy từ backend/seed_images (giấy phép
mở, xem credits.json).
"""

AMENITIES = [("Wifi", "wifi"), ("Điều hòa", "snowflake"), ("Bếp", "chef-hat"),
             ("Máy giặt", "washing-machine"), ("Chỗ đỗ xe", "car"), ("Hồ bơi", "waves"),
             ("TV", "tv"), ("Ban công", "sun"), ("Bồn tắm", "bath"),
             ("Cho phép thú cưng", "paw-print"), ("Phòng gym", "dumbbell"),
             ("Bữa sáng", "coffee")]

HOSTS = [
    ("host1@airbnb.local", "Nguyễn Văn An", "0901000001"),
    ("host2@airbnb.local", "Trần Thị Bình", "0901000002"),
    ("host3@airbnb.local", "Lê Hoàng Cường", "0901000003"),
    ("host4@airbnb.local", "Phạm Ngọc Diệp", "0901000004"),
    ("host5@airbnb.local", "Võ Minh Đức", "0901000005"),
]
GUESTS = [
    ("guest1@airbnb.local", "Phạm Minh Dũng", "0912000001"),
    ("guest2@airbnb.local", "Hoàng Thu Hà", "0912000002"),
    ("guest3@airbnb.local", "Võ Quốc Khánh", "0912000003"),
    ("guest4@airbnb.local", "Đặng Mai Linh", "0912000004"),
    ("guest5@airbnb.local", "Bùi Gia Huy", "0912000005"),
    ("guest6@airbnb.local", "Ngô Thảo Vy", "0912000006"),
    ("guest7@airbnb.local", "Trịnh Quang Nam", "0912000007"),
    ("guest8@airbnb.local", "Lý Khánh Ngân", "0912000008"),
]

# title, city, address, type, price, cleaning, guests, bedrooms, beds, baths,
# amenities, image groups (ảnh đầu tiên là ảnh bìa), description
ROOMS = [
    dict(title="Căn hộ view Hồ Tây yên bình", city="Hà Nội", address="12 Quảng An, Tây Hồ",
         type="entire", price=950_000, cleaning=100_000, guests=4, bedrooms=2, beds=2, baths=1,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "TV", "Ban công"],
         groups=["living", "bedroom", "bedroom", "kitchen", "bathroom"],
         desc="Căn hộ tầng 7 nhìn thẳng ra Hồ Tây, cách đường Xuân Diệu 2 phút đi bộ. "
              "Phòng khách rộng với cửa kính lớn đón nắng sớm, hai phòng ngủ có rèm cản sáng, "
              "bếp đầy đủ dụng cụ nấu ăn.\nXung quanh nhiều quán cà phê, bánh mì và tuyến đi bộ "
              "ven hồ dài 17 km – lý tưởng cho cặp đôi hoặc gia đình nhỏ."),
    dict(title="Studio phố cổ ấm cúng", city="Hà Nội", address="35 Hàng Bạc, Hoàn Kiếm",
         type="entire", price=650_000, cleaning=60_000, guests=2, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "Điều hòa", "TV", "Máy giặt"],
         groups=["bedroom", "living", "bathroom", "kitchen", "bedroom"],
         desc="Studio nhỏ xinh trong ngôi nhà ống giữa khu phố cổ, chỉ 5 phút đi bộ tới hồ Hoàn Kiếm "
              "và phố đi bộ cuối tuần. Nội thất gỗ ấm áp, giường queen, góc làm việc cạnh cửa sổ.\n"
              "Phù hợp khách công tác hoặc du lịch tự túc muốn trải nghiệm ẩm thực đường phố Hà Nội."),
    dict(title="Căn hộ dịch vụ Kim Mã", city="Hà Nội", address="102 Kim Mã, Ba Đình",
         type="entire", price=780_000, cleaning=80_000, guests=2, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Phòng gym", "TV"],
         groups=["living", "bedroom", "kitchen", "bathroom", "bedroom"],
         desc="Căn hộ dịch vụ có lễ tân 24/7, dọn phòng 2 lần/tuần, gần Lotte Center và khu ngoại giao "
              "đoàn. Thích hợp lưu trú dài ngày với bếp riêng, máy giặt và phòng gym chung tầng 3."),
    dict(title="Căn hộ cao cấp Landmark 81", city="TP. Hồ Chí Minh", address="720A Điện Biên Phủ, Bình Thạnh",
         type="entire", price=1_850_000, cleaning=180_000, guests=4, bedrooms=2, beds=2, baths=2,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Hồ bơi", "Phòng gym", "TV", "Ban công"],
         groups=["living", "bedroom", "pool", "kitchen", "bathroom"],
         desc="Căn hộ tầng 35 tòa Landmark Plus nhìn ra sông Sài Gòn và Thủ Thiêm. Khách được dùng hồ bơi "
              "vô cực, phòng gym và công viên Vinhomes Central Park 14 ha.\nĐi bộ tới trung tâm thương mại "
              "Vincom, 10 phút taxi vào Quận 1."),
    dict(title="Phòng riêng gần chợ Bến Thành", city="TP. Hồ Chí Minh", address="50 Lê Thánh Tôn, Quận 1",
         type="private", price=550_000, cleaning=50_000, guests=2, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "Điều hòa", "TV", "Bữa sáng"],
         groups=["bedroom", "bathroom", "living", "bedroom", "kitchen"],
         desc="Phòng riêng có phòng tắm riêng trong căn nhà phố của gia đình chủ nhà. Bữa sáng bánh mì – cà phê "
              "phin miễn phí. Đi bộ 5 phút tới chợ Bến Thành, phố đi bộ Nguyễn Huệ và Nhà thờ Đức Bà."),
    dict(title="Căn hộ Sunrise City 2 phòng ngủ", city="TP. Hồ Chí Minh", address="27 Nguyễn Hữu Thọ, Quận 7",
         type="entire", price=1_150_000, cleaning=120_000, guests=4, bedrooms=2, beds=3, baths=2,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Hồ bơi", "Chỗ đỗ xe", "TV"],
         groups=["living", "bedroom", "kitchen", "pool", "bathroom"],
         desc="Căn hộ 2 phòng ngủ khu Sunrise City, gần Lotte Mart và SC VivoCity. Có chỗ đỗ ô tô tầng hầm, "
              "hồ bơi ngoài trời và khu vui chơi trẻ em – phù hợp gia đình có con nhỏ."),
    dict(title="Villa biển Mỹ Khê có hồ bơi", city="Đà Nẵng", address="88 Võ Nguyên Giáp, Sơn Trà",
         type="entire", price=3_500_000, cleaning=350_000, guests=10, bedrooms=4, beds=5, baths=4,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Hồ bơi", "Chỗ đỗ xe", "TV", "Ban công", "Bồn tắm"],
         groups=["pool", "exterior", "living", "bedroom", "bathroom"],
         desc="Villa 3 tầng cách bãi biển Mỹ Khê 200 m, hồ bơi riêng 40 m², sân nướng BBQ và phòng karaoke. "
              "Bốn phòng ngủ đều có phòng tắm riêng, phù hợp nhóm bạn hoặc đại gia đình.\n"
              "Có nhân viên dọn dẹp hằng ngày và hỗ trợ đặt xe đi Hội An, Bà Nà Hills."),
    dict(title="Penthouse sông Hàn view pháo hoa", city="Đà Nẵng", address="36 Bạch Đằng, Hải Châu",
         type="entire", price=2_900_000, cleaning=280_000, guests=6, bedrooms=3, beds=3, baths=2,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "TV", "Ban công", "Bồn tắm", "Phòng gym"],
         groups=["living", "bedroom", "bathroom", "kitchen", "bedroom"],
         desc="Penthouse tầng 28 với ban công 30 m² nhìn trọn cầu Rồng và sông Hàn – vị trí đẹp nhất để xem "
              "Lễ hội pháo hoa quốc tế Đà Nẵng. Bồn tắm nằm cạnh cửa kính, bếp đảo hiện đại."),
    dict(title="Homestay đồi thông Đà Lạt", city="Đà Lạt", address="22 Trần Hưng Đạo, Phường 10",
         type="entire", price=720_000, cleaning=70_000, guests=4, bedrooms=2, beds=2, baths=1,
         amenities=["Wifi", "Bếp", "Chỗ đỗ xe", "Ban công", "Cho phép thú cưng"],
         groups=["cabin", "bedroom", "living", "cabin", "bathroom"],
         desc="Ngôi nhà gỗ trên đồi thông, sân vườn hoa cẩm tú cầu và lò sưởi cho những đêm se lạnh. "
              "Cách hồ Xuân Hương 2 km, chợ đêm Đà Lạt 3 km. Chủ nhà chào đón thú cưng."),
    dict(title="Bungalow gỗ thông giữa rừng", city="Đà Lạt", address="Đường Hoa Hồng, Phường 4",
         type="entire", price=980_000, cleaning=90_000, guests=3, bedrooms=1, beds=2, baths=1,
         amenities=["Wifi", "Chỗ đỗ xe", "Ban công", "Bữa sáng"],
         groups=["cabin", "cabin", "bedroom", "bathroom", "living"],
         desc="Bungalow gỗ biệt lập giữa rừng thông, hiên rộng ngắm bình minh và săn mây. Bữa sáng địa phương "
              "phục vụ tại phòng. Thích hợp cặp đôi muốn nghỉ dưỡng yên tĩnh."),
    dict(title="Phòng riêng ấm áp gần chợ đêm", city="Đà Lạt", address="8 Nguyễn Thị Minh Khai, Phường 1",
         type="private", price=420_000, cleaning=40_000, guests=2, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "TV", "Bữa sáng"],
         groups=["bedroom", "bathroom", "living", "bedroom", "cabin"],
         desc="Phòng riêng trong nhà phố trung tâm, đi bộ 3 phút ra chợ đêm và hồ Xuân Hương. Chăn lông "
              "ấm, nước nóng 24/7, có bữa sáng bánh căn và sữa đậu nành."),
    dict(title="Bungalow sát biển Nha Trang", city="Nha Trang", address="15 Trần Phú, Lộc Thọ",
         type="entire", price=1_200_000, cleaning=120_000, guests=3, bedrooms=1, beds=2, baths=1,
         amenities=["Wifi", "Điều hòa", "Hồ bơi", "TV", "Ban công", "Bữa sáng"],
         groups=["beach", "bedroom", "pool", "bathroom", "beach"],
         desc="Bungalow mái lá cách bãi tắm 50 m, hồ bơi chung giữa vườn dừa. Thuận tiện đi tour 4 đảo, "
              "Vinpearl và tắm bùn khoáng Tháp Bà."),
    dict(title="Căn hộ biển Trần Phú tầng cao", city="Nha Trang", address="60 Trần Phú, Lộc Thọ",
         type="entire", price=1_050_000, cleaning=100_000, guests=4, bedrooms=2, beds=2, baths=2,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Hồ bơi", "TV", "Ban công"],
         groups=["living", "bedroom", "beach", "kitchen", "bathroom"],
         desc="Căn hộ tầng 22 nhìn trọn vịnh Nha Trang, hồ bơi vô cực trên sân thượng. Ngay trung tâm, "
              "nhiều nhà hàng hải sản và quán bar ven biển."),
    dict(title="Nhà cổ ven sông Hoài", city="Hội An", address="9 Nguyễn Phúc Chu, Minh An",
         type="entire", price=890_000, cleaning=90_000, guests=4, bedrooms=2, beds=2, baths=1,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Ban công"],
         groups=["city_hoi-an", "bedroom", "living", "bathroom", "kitchen"],
         desc="Nhà gỗ trăm năm bên bờ sông Hoài, ngắm phố cổ lên đèn từ ban công. Kiến trúc nhà ống truyền "
              "thống được phục dựng, nội thất tre và gốm Thanh Hà."),
    dict(title="Homestay vườn rau Trà Quế", city="Hội An", address="Thôn Trà Quế, Cẩm Hà",
         type="private", price=650_000, cleaning=60_000, guests=2, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "Điều hòa", "Bữa sáng", "Chỗ đỗ xe"],
         groups=["bedroom", "city_hoi-an", "bathroom", "living", "bedroom"],
         desc="Phòng riêng giữa làng rau Trà Quế, có xe đạp miễn phí đạp ra phố cổ (3 km) và biển An Bàng. "
              "Khách có thể tham gia lớp nấu ăn cùng gia đình chủ nhà."),
    dict(title="Resort mini Bãi Trường", city="Phú Quốc", address="Bãi Trường, Dương Tơ",
         type="entire", price=2_400_000, cleaning=240_000, guests=6, bedrooms=3, beds=3, baths=3,
         amenities=["Wifi", "Điều hòa", "Hồ bơi", "TV", "Ban công", "Bữa sáng", "Chỗ đỗ xe"],
         groups=["beach", "pool", "bedroom", "bathroom", "living"],
         desc="Cụm 3 bungalow riêng tư hướng biển, hoàng hôn đẹp nhất đảo. Có hồ bơi, quầy bar bãi biển "
              "và đưa đón sân bay Phú Quốc miễn phí (15 phút)."),
    dict(title="Villa hồ bơi riêng Gành Dầu", city="Phú Quốc", address="Gành Dầu, Phú Quốc",
         type="entire", price=4_200_000, cleaning=400_000, guests=12, bedrooms=5, beds=6, baths=5,
         amenities=["Wifi", "Điều hòa", "Bếp", "Máy giặt", "Hồ bơi", "Chỗ đỗ xe", "TV", "Bồn tắm", "Ban công"],
         groups=["pool", "exterior", "living", "bedroom", "bathroom"],
         desc="Villa 5 phòng ngủ với hồ bơi riêng 60 m², gần VinWonders, Safari và Grand World. "
              "Bếp lớn, phòng ăn 12 chỗ – lý tưởng cho kỳ nghỉ đại gia đình hoặc team building."),
    dict(title="Phòng chung giá rẻ cho backpacker", city="Sa Pa", address="5 Cầu Mây, Sa Pa",
         type="shared", price=250_000, cleaning=0, guests=1, bedrooms=1, beds=1, baths=1,
         amenities=["Wifi", "Bữa sáng"],
         groups=["bedroom", "cabin", "bathroom", "living", "bedroom"],
         desc="Giường tầng trong phòng 6 người, có tủ khóa riêng và khu sinh hoạt chung ấm cúng. "
              "Hỗ trợ đặt tour trekking bản Cát Cát, Tả Van."),
]

COMMENTS = {
    5: ["Phòng sạch sẽ, chủ nhà rất thân thiện và chỉ chỗ ăn ngon quanh khu. Nhất định sẽ quay lại!",
        "Vị trí tuyệt vời, view thực tế còn đẹp hơn trong ảnh.",
        "Check-in tự động rất nhanh, mọi thứ đúng như mô tả.",
        "Giường êm, chăn ga thơm tho, phòng tắm sạch bong. Gia đình mình rất hài lòng.",
        "Chủ nhà hỗ trợ cả việc đặt xe và gợi ý lịch trình, quá chu đáo.",
        "Không gian yên tĩnh, ngủ rất ngon. Đáng từng đồng."],
    4: ["Phòng đẹp, tiện nghi đầy đủ, chỉ hơi ồn vào buổi tối cuối tuần.",
        "Giá hợp lý so với vị trí, chủ nhà phản hồi nhanh.",
        "Mọi thứ ổn, thang máy hơi chậm giờ cao điểm.",
        "Căn hộ rộng rãi, bếp đủ đồ. Wifi đôi lúc chập chờn."],
    3: ["Tạm ổn, nhưng nước nóng hơi yếu.", "Phòng đúng mô tả nhưng hơi xa trung tâm."],
}

CITY_SLUGS = {
    "Hà Nội": "ha-noi", "TP. Hồ Chí Minh": "ho-chi-minh", "Đà Nẵng": "da-nang", "Đà Lạt": "da-lat",
    "Nha Trang": "nha-trang", "Hội An": "hoi-an", "Phú Quốc": "phu-quoc", "Sa Pa": "sa-pa",
}

# Loại phòng của từng căn hộ (theo thứ tự ROOMS): (tên, kiểu, giá/đêm, sức chứa, giường, m², [số phòng])
CATEGORIES = {
    0: [("Nguyên căn 2 phòng ngủ", "entire", 950_000, 4, "2 giường đôi", 75, ["A701"])],
    1: [("Studio giường queen", "entire", 650_000, 2, "1 giường queen", 28, ["S01"])],
    2: [("Studio giường đôi", "double", 780_000, 2, "1 giường đôi", 32, ["P301", "P302", "P303", "P304"]),
        ("Căn hộ 1 phòng ngủ", "suite", 980_000, 3, "1 giường đôi + sofa giường", 45, ["P501", "P502"]),
        ("Căn hộ 2 phòng ngủ", "family", 1_350_000, 4, "2 giường đôi", 68, ["P801"])],
    3: [("Căn hộ 2 phòng ngủ view sông", "entire", 1_850_000, 4, "2 giường king", 82, ["L3505"])],
    4: [("Phòng đơn", "single", 450_000, 1, "1 giường đơn", 14, ["P201", "P202"]),
        ("Phòng đôi", "double", 550_000, 2, "1 giường đôi", 18, ["P301", "P302", "P303"]),
        ("Phòng gia đình", "family", 850_000, 4, "2 giường đôi", 26, ["P401"])],
    5: [("Nguyên căn 2 phòng ngủ", "entire", 1_150_000, 4, "1 giường đôi + 2 giường đơn", 76, ["B1208"])],
    6: [("Nguyên villa 4 phòng ngủ", "entire", 3_500_000, 10, "4 giường đôi + 1 giường đơn", 320, ["VILLA"])],
    7: [("Penthouse 3 phòng ngủ", "entire", 2_900_000, 6, "3 giường king", 150, ["PH01"])],
    8: [("Phòng đôi view đồi thông", "double", 720_000, 2, "1 giường đôi", 22, ["D1", "D2", "D3"]),
        ("Phòng gia đình", "family", 1_100_000, 4, "2 giường đôi", 32, ["F1", "F2"]),
        ("Giường tập thể", "dorm", 250_000, 1, "1 giường tầng", 6, ["G1", "G2", "G3", "G4"])],
    9: [("Bungalow gỗ", "double", 980_000, 3, "1 giường đôi + 1 giường đơn", 30, ["B1", "B2", "B3"])],
    10: [("Phòng đơn", "single", 350_000, 1, "1 giường đơn", 12, ["101", "102"]),
         ("Phòng đôi", "double", 420_000, 2, "1 giường đôi", 16, ["201", "202"])],
    11: [("Bungalow hướng vườn", "double", 1_200_000, 3, "1 giường king + sofa", 35, ["V1", "V2"]),
         ("Bungalow hướng biển", "double", 1_600_000, 3, "1 giường king + sofa", 35, ["S1", "S2"])],
    12: [("Nguyên căn 2 phòng ngủ", "entire", 1_050_000, 4, "2 giường đôi", 70, ["T2306"])],
    13: [("Nguyên căn nhà cổ", "entire", 890_000, 4, "2 giường đôi", 90, ["NHA"])],
    14: [("Phòng đôi hướng vườn", "double", 650_000, 2, "1 giường đôi", 20, ["R1", "R2", "R3"]),
         ("Phòng 2 giường đơn", "twin", 700_000, 2, "2 giường đơn", 22, ["T1", "T2"])],
    15: [("Phòng Deluxe giường đôi", "double", 1_600_000, 2, "1 giường king", 32, ["D101", "D102", "D103", "D104"]),
         ("Bungalow gia đình", "family", 2_400_000, 4, "2 giường queen", 48, ["B01", "B02"]),
         ("Suite hướng biển", "suite", 3_200_000, 6, "2 giường king + sofa", 75, ["S01"])],
    16: [("Nguyên villa 5 phòng ngủ", "entire", 4_200_000, 12, "5 giường king + 2 giường đơn", 450, ["VILLA"])],
    17: [("Giường tập thể", "dorm", 250_000, 1, "1 giường tầng", 6, ["G1", "G2", "G3", "G4", "G5", "G6"]),
         ("Phòng đôi riêng", "double", 550_000, 2, "1 giường đôi", 15, ["P1", "P2"])],
}

# Chính sách & phương án thanh toán của từng căn hộ
PETS_ALLOWED = {6, 8, 9, 16}
NO_CHILDREN = {1, 17}
PAY_AT_PROPERTY = {4, 8, 9, 10, 13, 14, 17}

# Tài khoản nhận tiền MẪU của chủ nhà (số tài khoản minh họa – chủ nhà tự sửa ở trang “Nhận thanh toán”)
HOST_PAYOUTS = {
    "host1@airbnb.local": ("970436", "Vietcombank", "1023456789", "NGUYEN VAN AN"),
    "host2@airbnb.local": ("970422", "MB Bank", "0901000002", "TRAN THI BINH"),
    "host3@airbnb.local": ("970407", "Techcombank", "19034567890123", "LE HOANG CUONG"),
    "host4@airbnb.local": ("970418", "BIDV", "31410001234567", "PHAM NGOC DIEP"),
    "host5@airbnb.local": ("970405", "Agribank", "5100205123456", "VO MINH DUC"),
}
