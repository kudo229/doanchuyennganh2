"""Author 20 Vietnamese scenario series, five distinct meeting stages each.

Synthetic templates are disclosed; no human review or real recordings claimed.
"""
from pathlib import Path
import json,csv,hashlib,random
from datetime import date,timedelta
from collections import Counter
OUT=Path(__file__).parent/'synthetic-100';OUT.mkdir(parents=True,exist_ok=True)
# topic | people | current fact | obstacle | option A | option B | five domain tasks
SEEDS='''
Ra mắt đồ uống ít đường|Phong,Thảo,Hải|Khảo sát ban đầu cho thấy khách quan tâm lượng đường trên nhãn|Nhà in chưa xác nhận màu của bao bì|thử bán tại hai cửa hàng|mở bán đồng loạt trên toàn quốc|tổng hợp phản hồi về độ ngọt;hoàn thiện bản nhãn dinh dưỡng;kiểm tra ảnh bao bì trên điện thoại;đối chiếu chi phí in;soạn hướng dẫn trưng bày
Ứng dụng đặt lịch phòng khám|Hà,Nam,Linh|Màn hình đặt lịch đã kết nối với dữ liệu thử|Hai người có thể đặt trùng một khung giờ|khóa lịch trong giao dịch|kiểm tra lịch chỉ ở giao diện|viết ca kiểm thử đặt trùng;thêm ràng buộc lịch hẹn;đo thời gian phản hồi máy chủ;rà soát thông báo xác nhận;viết hướng dẫn cho lễ tân
Ngày hội việc làm sinh viên|Minh,Quỳnh,Đạt|Tám doanh nghiệp đã xác nhận tham gia|Sân trường có thể không sử dụng được khi trời mưa|bố trí gian hàng trong nhà đa năng|dùng toàn bộ khu sân ngoài trời|kiểm đếm bàn ghế và ổ điện;vẽ sơ đồ vị trí gian hàng;kiểm tra luồng đăng ký ứng viên;lập danh sách tình nguyện viên;soạn hướng dẫn đón doanh nghiệp
Kiểm kê kho sách thư viện|An,Uyên,Khôi|Danh mục điện tử đã nhập đủ sách mới|Một số mã vạch cũ bị mờ|kiểm kê theo từng tầng|đóng toàn bộ thư viện để kiểm kê|đối chiếu mã sách với kệ;in nhãn thay cho mã vạch mờ;thử máy quét tại quầy mượn;tổng hợp sách thất lạc;viết quy trình cập nhật danh mục
Website bán đặc sản địa phương|Mai,Tuấn,Ngọc|Giỏ hàng đã tính được phí vận chuyển nội tỉnh|Đơn liên tỉnh chưa có bảng phí thống nhất|chỉ nhận đơn trong tỉnh ở bản đầu|nhận ngay mọi địa chỉ giao hàng|kiểm tra phép tính tổng đơn;cập nhật bảng phí vận chuyển;thử đơn hàng có nhiều sản phẩm;rà soát chính sách hoàn hàng;viết hướng dẫn xác nhận đơn
Triển lãm ảnh câu lạc bộ|Bảo,Trang,Vũ|Ban tổ chức đã chọn được ba mươi tác phẩm|Một số ảnh chưa có xác nhận quyền trưng bày|trưng bày bản in khổ vừa|dùng màn hình cho toàn bộ tác phẩm|liên hệ tác giả xin xác nhận;chuẩn bị chú thích cho tác phẩm;kiểm tra ánh sáng tại phòng;tính số khung ảnh cần thuê;soạn danh sách bàn giao tác phẩm
Hệ thống điểm danh bằng mã QR|Dũng,Hân,Phúc|Tạo mã theo buổi học đã chạy trên máy thử|Ảnh chụp mã có thể bị dùng lại|đổi mã theo thời gian ngắn|dùng một mã cố định cả học kỳ|kiểm thử mã hết hạn;thêm kiểm tra mã đã sử dụng;đo độ trễ khi nhiều người quét;rà soát thông báo lỗi;viết hướng dẫn cho giảng viên
Tập huấn an toàn phòng thí nghiệm|Sơn,Chi,Khang|Các phòng đã gửi danh sách người tham dự|Tủ dụng cụ thực hành chưa đủ kính bảo hộ|chia người học thành hai ca|tổ chức một ca cho toàn bộ người học|kiểm tra số kính bảo hộ;chuẩn bị tình huống xử lý tràn đổ;thử thiết bị trình chiếu;đối chiếu danh sách tham dự;viết phiếu xác nhận hoàn thành
Chuỗi video giới thiệu ngành học|Yến,Long,Trúc|Kịch bản phỏng vấn đã được giảng viên góp ý|Lịch quay đang trùng giờ học của khách mời|quay theo từng khách mời|tập trung mọi cảnh vào một buổi|xác nhận lịch khách mời;chỉnh kịch bản câu hỏi phỏng vấn;kiểm tra âm thanh bản dựng;đối chiếu quyền dùng nhạc;soạn mô tả và phụ đề video
Quản lý mượn thiết bị của khoa|Kiên,Ánh,Lộc|Danh sách thiết bị đã được chuẩn hóa mã|Một thiết bị có thể xuất hiện trong hai phiếu đang mở|khóa thiết bị khi xác nhận mượn|chỉ cảnh báo khi trả thiết bị|viết ca thử mượn đồng thời;bổ sung trạng thái đang được mượn;kiểm tra lịch sử giao nhận;rà soát quyền của thủ kho;viết hướng dẫn trả thiết bị
Chiến dịch phân loại rác tại ký túc xá|Oanh,Đức,Nhi|Ba dãy nhà đã đồng ý đặt thùng phân loại|Đơn vị thu gom chưa nhận riêng rác tái chế|thí điểm tại một dãy nhà|triển khai ngay toàn khu ký túc|khảo sát vị trí đặt thùng;thiết kế nhãn hướng dẫn phân loại;kiểm tra lịch thu gom thực tế;lập bảng theo dõi lượng rác;soạn nội dung hướng dẫn cư dân
Nâng cấp mạng phòng máy|Tâm,Trâm,Hiếu|Đã đo được băng thông khi phòng máy sử dụng ít|Tín hiệu suy giảm ở dãy bàn cuối phòng|thay dây và đo lại từng dãy|mua thêm bộ phát trước khi đo|kiểm tra đầu nối tại các bàn;lập sơ đồ tuyến dây;đo tải khi toàn bộ máy hoạt động;đối chiếu cấu hình bộ chuyển mạch;viết biên bản nghiệm thu mạng
Đặt món cho căn tin trường|Thành,Vy,Quân|Danh sách món ăn đã hiển thị theo ngày|Món hết có thể vẫn xuất hiện trong giỏ hàng|xác nhận số lượng khi thanh toán|chỉ cập nhật hết món cuối ngày|thử đặt món còn một suất;bổ sung kiểm tra tồn món;kiểm tra phiếu nhận món;rà soát thông báo hoàn tiền;viết hướng dẫn cho nhân viên bếp
Lịch trực hỗ trợ sinh viên|Phương,Huy,Tuyết|Nhóm đã tổng hợp được khung giờ rảnh|Hai thành viên đang được xếp cùng một ca bắt buộc|đổi ca theo đề nghị có xác nhận|cho phép tự sửa lịch không cần duyệt|đối chiếu lịch học thành viên;đề xuất lịch trực thay thế;kiểm tra thông báo đổi ca;rà soát số ca của từng người;viết hướng dẫn bàn giao ca
Đăng ký giải chạy gây quỹ|Lâm,Diễm,Trí|Biểu mẫu đã nhận được hai trăm lượt đăng ký|Nhiều người chưa chọn cỡ áo|khóa danh sách áo sau khi xác nhận|đặt áo theo số đăng ký chưa xác nhận|đối chiếu cỡ áo từng người;cập nhật biểu mẫu xác nhận;kiểm tra luồng nhận số báo danh;dự toán nước uống tại trạm;soạn hướng dẫn ngày thi đấu
Kho lưu trữ tài liệu số|Huệ,Toàn,Thư|Tài liệu đã được chia theo học kỳ|Tệp trùng tên có thể ghi đè bản cũ|lưu phiên bản theo từng lần tải|thay tệp cũ khi tên giống nhau|kiểm tra tài liệu trùng tên;bổ sung mã phiên bản;thử khôi phục một bản trước;rà soát quyền truy cập thư mục;viết hướng dẫn đặt tên tài liệu
Khảo sát trải nghiệm xe buýt trường|Hòa,My,Việt|Tổ khảo sát đã ghi nhận các giờ đông khách|Phiếu khảo sát chưa phân biệt chiều đi và chiều về|tách câu hỏi theo chiều di chuyển|gộp mọi chuyến vào một câu hỏi|kiểm tra các câu trả lời thiếu;chỉnh biểu mẫu chiều di chuyển;thử bảng thống kê theo tuyến;đối chiếu số lượt từng khung giờ;soạn báo cáo gửi đơn vị vận hành
Sổ theo dõi thực tập doanh nghiệp|Tùng,Ly,Hoàng|Sinh viên đã nhập được nhật ký tuần đầu|Người hướng dẫn chưa xem được đúng nhóm phụ trách|phân quyền theo nhóm thực tập|cho mọi người hướng dẫn xem toàn bộ|kiểm tra tài khoản hướng dẫn;bổ sung liên kết nhóm phụ trách;thử nhận xét nhật ký tuần;rà soát dữ liệu cá nhân hiển thị;viết hướng dẫn xác nhận tiến độ
Đặt chỗ phòng tự học|Nga,Châu,Bình|Sơ đồ chỗ ngồi đã khớp với phòng thực tế|Người đặt chưa đến vẫn giữ chỗ quá lâu|giải phóng chỗ khi quá thời gian xác nhận|giữ chỗ đến cuối buổi dù không đến|thử đặt chỗ rồi không xác nhận;bổ sung thời hạn giữ chỗ;kiểm tra lịch sử hủy đặt;đối chiếu số chỗ từng phòng;viết hướng dẫn nhận chỗ
Hội thảo nghiên cứu sinh viên|Hạnh,Đăng,Nhật|Danh sách báo cáo đã có đủ tên người trình bày|Hai báo cáo đang trùng lịch của cùng người phản biện|xếp phiên theo lĩnh vực gần nhau|xếp phiên theo thứ tự đăng ký|đối chiếu lịch người phản biện;đề xuất lịch phiên thay thế;kiểm tra thiết bị tại từng phòng;rà soát tên tác giả trên chương trình;soạn hướng dẫn nộp slide
'''.strip().splitlines()
LABELS={'K':'KHAC','T':'THAO_LUAN','Q':'QUYET_DINH','G':'GIAO_VIEC'}
dialogues=[];annotations=[];review=[]
for idx,seed in enumerate(SEEDS):
    title,names,fact,obstacle,option,alternative,tasks=seed.split('|')
    lead,a,b=names.split(',');t1,t2,t3,t4,t5=tasks.split(';')
    group=f'synth_story_{idx+1:02d}';base=date(2026,12,1)+timedelta(days=idx%10)
    def day(n):return (base+timedelta(days=n)).strftime('%d/%m/%Y')
    phases=[]
    # Tuples are (label, speaker, text). Decisions are commitments of this group,
    # not keywords quoted in a question; source utterances remain single-sentence.
    phases.append(('khởi động',0,[
      ('K',lead,f'Chào {a} và {b}, mọi người nghe rõ chứ?'),
      ('T',lead,f'Hôm nay mình trao đổi về {title.lower()}.'),
      ('T',a,fact+'.'),('T',b,obstacle+'.'),
      ('T',lead,f'Nếu chọn {alternative} thì rủi ro lớn nhất là gì?'),
      ('T',a,'Em chưa có đủ số liệu để khẳng định phương án đó phù hợp.'),
      ('Q',lead,f'Đợt đầu mình chọn {option}.'),
      ('Q',b,f'Vậy {alternative} chưa nằm trong phạm vi đợt này.'),
      ('G',lead,f'{a} phụ trách {t1} trước ngày {day(3)}.'),
      ('G',a,f'Phần {t1} để em nhận.'),
      ('G',lead,f'{b} làm giúp nhóm việc {t2}, hạn là ngày {day(4)}.'),
      ('G',b,f'Em sẽ gửi kết quả {t2} sau khi rà soát xong.'),
      ('T',lead,'Có cần đổi hạn ngay hôm nay không?'),
      ('T',b,'Em mới đề xuất thêm thời gian chứ chưa xin đổi mốc đã nhận.'),
      ('Q',lead,'Giữ các mốc vừa ghi cho đến khi cả nhóm xác nhận thay đổi.'),
      ('G',lead,f'Tôi sẽ {t4} trước buổi rà soát ngày {day(2)}.'),
      ('T',a,'Các nhận xét đầu tiên chưa phải kết quả nghiệm thu.'),
      ('T',b,'Nếu phát hiện thiếu dữ liệu thì em báo để cùng xử lý.'),
      ('K',a,'Em xin phép lấy cốc nước trước khi quay lại làm việc.'),
      ('K',lead,f'Cảm ơn hai bạn, hẹn buổi rà soát ngày {day(2)}.')]))
    phases.append(('lập kế hoạch chi tiết',1,[
      ('K',b,f'Chào cả nhóm, hôm nay {a} vào họp đúng giờ rồi nhé.'),
      ('T',a,f'Em đã bắt đầu {t1} nhưng chưa hoàn thành.'),
      ('T',b,f'Phần {t2} hiện đang được chuẩn bị.'),
      ('T',lead,f'Vướng mắc cần nhớ vẫn là: {obstacle.lower()}.'),
      ('T',a,'Mình có nên bỏ bước kiểm tra chéo cho nhanh không?'),
      ('Q',lead,'Bước kiểm tra chéo vẫn phải giữ trong kế hoạch.'),
      ('Q',b,'Kết quả chỉ được coi là bản thử cho đến khi có người kiểm tra.'),
      ('G',lead,f'{a} gửi bản nháp {t1} trước 15 giờ ngày {day(2)}.'),
      ('G',a,'Em nhận mốc 15 giờ và sẽ gửi ngay trong nhóm làm việc.'),
      ('G',lead,f'{b} chuẩn bị các điều kiện để {t3} vào ngày {day(5)}.'),
      ('T',b,'Em còn cần kết quả của phần trước để thực hiện đầy đủ.'),
      ('Q',lead,'Nếu phần trước chưa xong thì chưa tiến hành bước kiểm tra cuối.'),
      ('G',b,f'Em sẽ ghi riêng những điều kiện còn thiếu của việc {t3}.'),
      ('T',a,'Câu nói vừa rồi là cam kết chuẩn bị chứ chưa phải báo cáo đã xong.'),
      ('G',lead,f'Tôi nhận {t4} và cập nhật cho nhóm trước ngày {day(3)}.'),
      ('T',b,'Mốc cuối của phần em vẫn chưa thay đổi so với buổi trước.'),
      ('Q',lead,'Chưa phát hành kết quả ra bên ngoài khi mới có bản nháp.'),
      ('T',a,'Đề nghị dời hạn vẫn cần được trao đổi nếu sau này có phát sinh.'),
      ('K',b,'Em đã nghe rõ, cảm ơn mọi người.'),
      ('K',lead,'Mọi người nghỉ ít phút rồi tiếp tục công việc nhé.')]))
    phases.append(('rà soát tiến độ',2,[
      ('K',lead,f'{a} và {b} có nghe được âm thanh không?'),
      ('T',a,f'Em đã hoàn thành {t1} và gửi bản nháp để kiểm tra.'),
      ('T',b,f'Em đã xem bản nháp nhưng phần {t2} của em vẫn chưa xong.'),
      ('T',lead,f'Kết quả {t4} hiện chưa đủ để kết luận đã sẵn sàng.'),
      ('T',a,'Phần đã gửi có một vài chỗ cần kiểm tra lại theo góp ý.'),
      ('Q',lead,'Chấp nhận bản nháp làm đầu vào cho vòng kiểm tra kế tiếp.'),
      ('Q',b,'Chưa đánh dấu toàn bộ công việc là hoàn tất ở buổi này.'),
      ('G',lead,f'{a} sửa các điểm được góp ý trong việc {t1} trước ngày {day(4)}.'),
      ('G',a,'Em sẽ cập nhật bản sửa và giữ lại bản trước để đối chiếu.'),
      ('T',b,'Em muốn thêm thời gian nhưng chưa đề xuất được mốc cụ thể.'),
      ('T',lead,'Nếu dời một phần thì bước kiểm tra cuối sẽ bị ảnh hưởng thế nào?'),
      ('G',b,f'Em sẽ gửi tình trạng {t2} vào cuối ngày {day(3)} để nhóm quyết định.'),
      ('Q',lead,'Trong lúc chưa chốt mốc mới, hạn đã nhận vẫn còn hiệu lực.'),
      ('G',lead,f'{b} lưu các bằng chứng khi thực hiện việc {t3}.'),
      ('T',a,'Kết quả lần đầu chưa đủ để so sánh với bản sau nếu thiếu bằng chứng.'),
      ('G',lead,f'Tôi sẽ ghi lại các mục cần xác nhận trước khi {t5}.'),
      ('T',b,'Em chưa thể xác nhận việc kiểm tra đã đạt yêu cầu.'),
      ('T',lead,'Nhóm còn phải phân biệt mục đã xong với mục mới được nhận.'),
      ('K',a,'Em cần ra ngoài một lát sau buổi họp này.'),
      ('K',lead,'Cảm ơn các bạn đã cập nhật rõ tình trạng.')]))
    phases.append(('xử lý thay đổi',3,[
      ('K',a,'Chào mọi người, em đã có mặt.'),
      ('T',b,f'Phần {t2} đang bị chậm vì {obstacle.lower()}.'),
      ('T',lead,f'Trước đó nhóm đã cân nhắc {alternative} nhưng không chọn.'),
      ('T',a,'Nếu chỉ đổi người phụ trách mà không đổi hạn thì có kịp không?'),
      ('Q',lead,f'Tạm thời nhóm giữ {b} phụ trách phần đang chậm.'),
      ('G',lead,f'{b} tiếp tục {t2} theo mốc ngày {day(4)}.'),
      ('T',b,'Em xác nhận không thể bảo đảm mốc đó với điều kiện hiện tại.'),
      ('Q',lead,f'Hủy phân công vừa nhắc cho {b}, chuyển phần {t2} sang {a}.'),
      ('Q',a,f'Mốc mới của việc {t2} là ngày {day(6)}, thay cho ngày {day(4)}.'),
      ('G',a,f'Em nhận {t2} và sẽ hoàn thành trước 17 giờ ngày {day(6)}.'),
      ('G',lead,f'{b} bàn giao phần đã làm của việc {t2} cho {a} trước trưa ngày {day(4)}.'),
      ('T',b,'Phần em đã làm chỉ là bản nháp chứ chưa được kiểm tra.'),
      ('Q',lead,'Không xóa các bản nháp trước khi người nhận xác nhận bàn giao.'),
      ('G',b,'Em sẽ kèm danh sách những chỗ còn thiếu trong lần bàn giao.'),
      ('G',lead,f'Tôi xác nhận lại điều kiện để {t3} sau khi phần sửa đã xong.'),
      ('T',a,'Em có thể đề nghị hỗ trợ thêm nếu phát hiện vấn đề mới.'),
      ('T',b,'Đề nghị hỗ trợ không có nghĩa là tự đổi người chịu trách nhiệm.'),
      ('T',lead,'Bản tổng hợp cần thể hiện mốc mới, không chỉ chép lại mốc cũ.'),
      ('K',a,'Em cảm ơn mọi người đã trao đổi rõ.'),
      ('K',lead,'Buổi họp kết thúc ở đây nhé.')]))
    phases.append(('nghiệm thu và bàn giao',7,[
      ('K',lead,'Chào hai bạn, mình xem lại kết quả cuối nhé.'),
      ('T',a,f'Em đã hoàn thành phần {t2} theo mốc mới và gửi để kiểm tra.'),
      ('T',b,f'Nhóm đã thực hiện việc {t3} sau khi nhận đủ bản sửa.'),
      ('T',lead,f'Kết quả {t4} đã có trong hồ sơ làm việc.'),
      ('T',a,'Chỉ còn một ghi chú nhỏ cần bổ sung vào tài liệu sử dụng.'),
      ('Q',lead,'Nhóm chấp nhận kết quả kiểm tra của đợt này.'),
      ('Q',b,f'Tiếp tục giữ phạm vi {option}, chưa mở rộng sang {alternative}.'),
      ('G',lead,f'{b} thực hiện việc {t5} trước ngày {day(9)}.'),
      ('G',b,'Phần tài liệu bàn giao để em phụ trách.'),
      ('G',lead,f'{a} kiểm tra chéo tài liệu của {b} trước 16 giờ ngày {day(10)}.'),
      ('T',a,'Em chưa kiểm tra tài liệu nên không ghi là đã xác nhận.'),
      ('Q',lead,'Hồ sơ chỉ được chốt sau khi hoàn tất lượt kiểm tra chéo.'),
      ('G',lead,'Tôi sẽ gửi thông báo bàn giao sau khi nhận đủ xác nhận.'),
      ('T',b,'Thông báo đó chưa có ngày gửi cố định vì còn phụ thuộc việc kiểm tra.'),
      ('Q',a,'Các vấn đề phát sinh sau bàn giao được ghi thành mục theo dõi riêng.'),
      ('G',lead,f'{b} giữ lại danh sách vấn đề chưa xử lý cùng hồ sơ bàn giao.'),
      ('T',a,'Hoàn thành đợt này không có nghĩa mọi nhu cầu tương lai đều đã được đáp ứng.'),
      ('T',lead,'Chúng ta cần ghi đúng phần đã nghiệm thu và phần còn theo dõi.'),
      ('K',b,'Cảm ơn các bạn đã phối hợp trong đợt vừa rồi.'),
      ('K',lead,'Chúc mọi người một buổi làm việc thuận lợi.')]))
    for phase_index,(phase,offset,lines) in enumerate(phases):
        sid=f'synthetic_{idx*5+phase_index+1:03d}'
        uid=lambda n:f'{sid}_u{n:03d}'
        units=[];segments=[];decisions=[];actions=[]
        for i,(code,speaker,text) in enumerate(lines,1):
            segment_id=f'{sid}_s{i:03d}'
            segments.append(dict(id=segment_id,sequence_order=i-1,speaker=speaker,text=text,start=None,end=None))
            note='Nhãn do AI đề xuất; xem ngữ cảnh, phân biệt đề xuất/đã chốt và đã làm/sẽ làm.'
            units.append(dict(unit_id=uid(i),segment_id=segment_id,text=text,label=LABELS[code],note=note))
            review.append(dict(sample_id=sid,group_id=group,topic=title,phase=phase,speaker=speaker,unit_id=uid(i),text=text,label_suggested=LABELS[code],human_label='',reviewed_by='',review_notes=''))
            if code=='Q':decisions.append(dict(id=f'{sid}_d{len(decisions)+1}',text=text,state='active',source_unit_ids=[uid(i)],supersedes=None))
        if phase_index==3:
            decisions[0]['state']='superseded';decisions[1]['supersedes']=decisions[0]['id']
        dialogue=dict(schema_version='1.0',sample_id=sid,group_id=group,
            metadata=dict(source_type='ai_authored_synthetic',generated_by='Codex (AI assistant)',review_status='draft_pending_human_review',
                topic=title,domain=title,phase=phase,scenario_series=group,template_family=f'meeting_stage_{phase_index+1}',language='vi',audio_available=False,
                generation_method='20 authored domain seeds x 5 meeting-stage templates; not 100 independent real meetings'),
            input=dict(meeting_id=None,meeting_date=(base+timedelta(days=offset)).isoformat(),date_basis='synthetic_scenario',segments=segments,actions=None))
        # An extractive draft reference is traceable; not a human-written gold summary.
        refs=[i for i,(code,_,_) in enumerate(lines,1) if code=='Q' or (phase_index in (2,4) and i==2) or (code=='G' and i in (8,9,10,11,16))]
        reference=' '.join(lines[i-1][2] for i in refs)
        annotation=dict(schema_version='1.0',sample_id=sid,review_status='draft_pending_human_review',annotator='AI draft; not a human annotator',reviewed_by=None,
            units=units,reference_summary=reference,reference_summary_type='synthetic_extractive_draft',summary_source_unit_ids=[uid(i) for i in refs],
            decision_events=decisions,gold_actions=actions,
            annotation_note='Legacy field gold_actions is empty: no validated action extraction labels are claimed; this release focuses on four-class sentence labels.')
        dialogues.append(dialogue);annotations.append(annotation)
assert len(dialogues)==100 and len({d['group_id'] for d in dialogues})==20
for name,rows in [('dialogues.jsonl',dialogues),('annotations.jsonl',annotations)]:
    (OUT/name).write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n',encoding='utf-8')
counts=Counter(r['label_suggested'] for r in review)
manifest=dict(schema_version='1.0',purpose='pilot_development',final_test_eligible=False,
    source_type='ai_authored_synthetic',human_reviewed_samples=0,dialogue_count=100,group_count=20,unit_count=len(review),label_counts=dict(counts),
    split_policy='All five stages of the same story must stay in one group; shared template families cross groups, so held-out synthetic scores do not establish generalization to real meetings.',
    generation_method='20 domain-specific scenario seeds with 5 shared meeting-stage templates; no audio and no external dataset copied.',
    samples=[dict(sample_id=d['sample_id'],group_id=d['group_id'],role='pilot_development') for d in dialogues])
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'review-labels.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(review[0]));writer.writeheader();writer.writerows(review)
text=['# 100 hội thoại tiếng Việt tổng hợp — bản nháp cần duyệt','',
'20 chuỗi kịch bản × 5 buổi: khởi động, lập kế hoạch, rà soát, xử lý thay đổi, bàn giao. Không phải 100 bản ghi âm/cuộc họp thực độc lập.','']
for d,a in zip(dialogues,annotations):
    text += [f"## {d['sample_id']} — {d['metadata']['topic']} — {d['metadata']['phase']}",'',f"Nhóm: {d['group_id']}; ngày giả định: {d['input']['meeting_date']}.",'']
    for seg,unit in zip(d['input']['segments'],a['units']):text.append(f"- **{seg['speaker']}** [{unit['label']}]: {seg['text']}")
    text+=['','**Bản trích tham khảo do AI tạo, chưa duyệt:** '+a['reference_summary'],'']
(OUT/'hoi-thoai.md').write_text('\n'.join(text),encoding='utf-8')
print(json.dumps({'dialogues':100,'groups':20,'units':len(review),'labels':dict(counts),'human_reviewed':0,'output':str(OUT)},ensure_ascii=False,indent=2))
