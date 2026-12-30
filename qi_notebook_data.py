# -*- coding: utf-8 -*-
"""齐斯的本子：两篇固定日志的原作内容 + 用户新增记录读写。

data/qi_notebooks.json 里只存用户自己添加的记录；原作记录写死在下面的常量里，
每次加载都放在最前面，保证“原作内容不可改、不可删”。
"""
import copy
import datetime

import store

DEATH = "death"
QISI = "qisi"
ORDER = (DEATH, QISI)

ORIGINAL_RECORDS = {
    DEATH: [
        {
            'id': 'origin_death_changxu_doushou',
            'date': '2035-04-27',
            'deceased': '常胥',
            'cause': '被海神权杖贯穿胸膛，压碎五脏六腑',
            'original': True,
        },
        {
            'id': 'origin_death_liuyuhan',
            'date': '2035-04-27',
            'deceased': '刘雨涵',
            'cause': '被匕首刺入心口致死',
            'original': True,
        },
    ],
    QISI: [
        {
            'id': 'origin_qisi_1',
            'date': '2029-03-12',
            'cause': '1、车祸？太脏了，碎一地打扫起来很麻烦。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_002',
            'date': '2029-03-29',
            'cause': '2、坠楼？多半不是摔死的，被发现了之后照片会上论坛吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_003',
            'date': '2029-04-15',
            'cause': '3、溺水？泡成巨人观之后好像可以喜提一个齐斯玩偶。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_004',
            'date': '2029-05-02',
            'cause': '4、触电？……死了之后找不到理发师。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_005',
            'date': '2029-05-18',
            'cause': '5、火灾？全是烟，应该是闷死的；事实证明起火的感觉不好受。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_006',
            'date': '2029-06-04',
            'cause': '6、煤气中毒？难得可以没那么痛苦，但死状实在惨不忍睹。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_007',
            'date': '2029-06-21',
            'cause': '7、食物中毒？是指望我在马桶上去死吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_008',
            'date': '2029-07-08',
            'cause': '8、过敏？就算是出高价也很难有标本师愿意接手这样一具尸体了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_009',
            'date': '2029-07-25',
            'cause': '9、异物卡喉？看起来像喜剧角色犯傻的戏码。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_010',
            'date': '2029-08-11',
            'cause': '10、噎死？嚯，还是饿死鬼。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_011',
            'date': '2029-08-27',
            'cause': '11、被高空坠物砸中？很像真的，等偶遇再说吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_012',
            'date': '2029-09-13',
            'cause': '12、电梯事故？有棺材是好事，但光天化日下被人捞出来还是算了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_013',
            'date': '2029-09-30',
            'cause': '13、踩踏事件？成功被人踩成臊子，很可惜地球online没有这种成就。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_014',
            'date': '2029-10-17',
            'cause': '14、火车车祸？脸可能会糊在前面人椅背上。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_015',
            'date': '2029-11-03',
            'cause': '15、飞机失事？找不到尸体，是啊，埋什么。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_016',
            'date': '2029-11-20',
            'cause': '16、沉船？至少也该是泰坦尼克号的规模才是。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_017',
            'date': '2029-12-07',
            'cause': '17、过山车事故？为什么找死也要排队，好多人。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_018',
            'date': '2029-12-23',
            'cause': '18、跳楼机故障？和上面那个坐一桌去，好吵。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_019',
            'date': '2030-01-09',
            'cause': '19、滑倒摔死？听起来更像喜剧演员了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_020',
            'date': '2030-01-26',
            'cause': '20、楼梯滚落？听起来像是七八十才会有的毛病，再说吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_021',
            'date': '2030-02-12',
            'cause': '21、工地事故？不想去工地转悠。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_022',
            'date': '2030-03-01',
            'cause': '22、心肌埂塞？好平淡。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_023',
            'date': '2030-03-18',
            'cause': '23、塌方被埋？啊，我也要吃土吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_024',
            'date': '2030-04-04',
            'cause': '24、危房倒塌？不能变成凶宅厉鬼吓唬人就没意义了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_025',
            'date': '2030-04-20',
            'cause': '25、沼气中毒？好脏。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_026',
            'date': '2030-05-07',
            'cause': '26、雷击？太过突然。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_027',
            'date': '2030-05-24',
            'cause': '27、冻死？保鲜不错，太冷了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_028',
            'date': '2030-06-10',
            'cause': '28、中暑热死？好热，会忍不住开空调。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_029',
            'date': '2030-06-27',
            'cause': '29、渴死？没有很想去沙漠死掉的意思。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_030',
            'date': '2030-07-14',
            'cause': '30、饿死？死前会看起来骨瘦如柴，好丑。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_031',
            'date': '2030-07-30',
            'cause': '31、被烟呛死？好窝囊，这得有多不小心。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_032',
            'date': '2030-08-16',
            'cause': '32、地震？死后能咒谁。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_033',
            'date': '2030-09-02',
            'cause': '33、海啸？死前会浑身湿哒哒的吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_034',
            'date': '2030-09-19',
            'cause': '34、泥石流？衣服会弄脏。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_035',
            'date': '2030-10-06',
            'cause': '35、火山爆发？江城附近没有火山。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_036',
            'date': '2030-10-23',
            'cause': '36、雪崩？江城没有这么大的雪。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_037',
            'date': '2030-11-09',
            'cause': '37、普通感冒？感觉白死了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_038',
            'date': '2030-11-25',
            'cause': '38、发烧？听起来是个不会就医的废物。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_039',
            'date': '2030-12-12',
            'cause': '39、肺炎？扰民。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_040',
            'date': '2030-12-29',
            'cause': '40、哮喘发作？要一直服药，或者吵。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_041',
            'date': '2031-01-15',
            'cause': '41、心脏病突发？没有心脏病，这东西怎么患得。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_042',
            'date': '2031-02-01',
            'cause': '42、兴奋致死？太喜庆了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_043',
            'date': '2031-02-18',
            'cause': '43、脑溢血？尸体怎么办。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_044',
            'date': '2031-03-07',
            'cause': '44、中风瘫痪？死之前会很绝望。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_045',
            'date': '2031-03-23',
            'cause': '45、公交车车祸？陪葬品太多。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_046',
            'date': '2031-04-09',
            'cause': '46、爬山摔死？前摇太累。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_047',
            'date': '2031-04-26',
            'cause': '47、吸入纤维？好像没有用抱枕的习惯，另外，太怪异。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_048',
            'date': '2031-05-13',
            'cause': '48、烫死？很痛，伤口也会很大面积。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_049',
            'date': '2031-05-30',
            'cause': '49、热水器触电？太有戏剧性，死得不明不白。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_050',
            'date': '2031-06-16',
            'cause': '50、癌症？真凄惨。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_051',
            'date': '2031-07-02',
            'cause': '51、白血病？狼狈。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_052',
            'date': '2031-07-19',
            'cause': '52、渐冻症？同理，死前做什么呢。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_053',
            'date': '2031-08-05',
            'cause': '53、阿尔茨海默病？像傻子。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_054',
            'date': '2031-08-22',
            'cause': '54、帕金森？没办法继续做标本了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_055',
            'date': '2031-09-08',
            'cause': '55、癫痫发作？社死。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_056',
            'date': '2031-09-25',
            'cause': '56、狂犬病？我大概不是狗，嘬嘬嘬。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_057',
            'date': '2031-10-12',
            'cause': '57、破伤风？消毒没做好的失败案例。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_058',
            'date': '2031-10-28',
            'cause': '58、败血症？太倒霉。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_059',
            'date': '2031-11-14',
            'cause': '59、艾滋病？怎么会出现就是个问题。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_060',
            'date': '2031-12-01',
            'cause': '60、肺结核？学电影主角吐血吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_061',
            'date': '2031-12-18',
            'cause': '61、疟疾？忽冷忽热，好烦。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_062',
            'date': '2032-01-04',
            'cause': '62、朊病毒？好恶心。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_063',
            'date': '2032-01-21',
            'cause': '63、手术意外？谁负责。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_064',
            'date': '2032-02-07',
            'cause': '64、被狗咬死？好丢脸，那只狗终于不想吃饭了吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_065',
            'date': '2032-02-23',
            'cause': '65、被蛇咬死？哪来的蛇，不想看。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_066',
            'date': '2032-03-11',
            'cause': '66、被野生动物弄死？自找的，去动物园做什么。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_067',
            'date': '2032-03-28',
            'cause': '67、被毒死？哪位宿敌心愿成真。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_068',
            'date': '2032-04-14',
            'cause': '68、被寄生虫咬死？脏乱的个人习惯才会导致这种情况吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_069',
            'date': '2032-05-01',
            'cause': '69、被蝎子蜇？好痛。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_070',
            'date': '2032-05-18',
            'cause': '70、被鲨鱼咬死？不想下水。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_071',
            'date': '2032-06-03',
            'cause': '71、被鳄鱼拖走？被吃掉的话就没有尸体了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_072',
            'date': '2032-06-20',
            'cause': '72、被熊拍死？北边才有熊吧，野生的话。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_073',
            'date': '2032-07-07',
            'cause': '73、吃菌子？死前表演过于失态。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_074',
            'date': '2032-07-24',
            'cause': '74、在门槛绊倒？老实说我还不是高龄人士。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_075',
            'date': '2032-08-10',
            'cause': '75、上吊？太安静。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_076',
            'date': '2032-08-27',
            'cause': '76、被砍掉脑袋？太老太典型。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_077',
            'date': '2032-09-13',
            'cause': '77、被刀捅入脑子？死得像鬼屋NPC。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_078',
            'date': '2032-09-29',
            'cause': '78、被枪杀？太普通，是匪徒做的吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_079',
            'date': '2032-10-16',
            'cause': '79、被刀捅入心脏？死前要疼好一会的。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_080',
            'date': '2032-11-02',
            'cause': '80、被掐死？死得好丑。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_081',
            'date': '2032-11-19',
            'cause': '81、被枕头闷死？谁要玩的枕头大战。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_082',
            'date': '2032-12-06',
            'cause': '82、被绳子勒死？没品的谋杀方式。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_083',
            'date': '2032-12-23',
            'cause': '83、被活埋？好无聊，能塞个手机到棺材里吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_084',
            'date': '2033-01-08',
            'cause': '84、被分尸？人民碎片怎么拼，话说我也是商鞅吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_085',
            'date': '2033-01-25',
            'cause': '85、被人推下站台？闲的？X',
            'original': True,
        },
        {
            'id': 'origin_qisi_086',
            'date': '2033-02-11',
            'cause': '86、遭抢劫被杀？太土了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_087',
            'date': '2033-02-28',
            'cause': '87、被绑架撕票？打电话给谁。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_088',
            'date': '2033-03-17',
            'cause': '88、被仇人刺杀？那是pdd套路了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_089',
            'date': '2033-04-03',
            'cause': '89、被情杀？还要先谈恋爱。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_090',
            'date': '2033-04-20',
            'cause': '90、被误杀？该死的岂不是爽了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_091',
            'date': '2033-05-06',
            'cause': '91、被炸死？尸体不要了吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_092',
            'date': '2033-05-23',
            'cause': '92、被恐怖袭击？毫无缘由。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_093',
            'date': '2033-06-09',
            'cause': '93、战争阵亡？为了联邦而死，呵呵。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_094',
            'date': '2033-06-26',
            'cause': '94、被枪决？我的伪装竟然这样劣质。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_095',
            'date': '2033-07-13',
            'cause': '95、被暗杀？果然不够小心。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_096',
            'date': '2033-07-30',
            'cause': '96、被注射药剂？谁知道有没有奇怪的药效。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_097',
            'date': '2033-08-16',
            'cause': '97、被砖头拍死？自我了断的低级手法。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_098',
            'date': '2033-09-01',
            'cause': '98、服安眠药？晕。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_099',
            'date': '2033-09-18',
            'cause': '99、割腕？会被误以为是抑郁症。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_100',
            'date': '2033-10-05',
            'cause': '100、自愿服毒？都有毒药了，不如喂给别人。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_101',
            'date': '2033-10-22',
            'cause': '101、烧炭？看起来更像谋杀案了，会被写入小说吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_102',
            'date': '2033-11-08',
            'cause': '102、跳海？漂流瓶齐斯.zip已送达。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_103',
            'date': '2033-11-25',
            'cause': '103、卧轨？被撞得面目全非。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_104',
            'date': '2033-12-11',
            'cause': '104、饮弹自尽？需要一把不卡的枪，麻烦。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_105',
            'date': '2033-12-28',
            'cause': '105、藏衣柜里等死？很有意思，但是也好无聊，手机没法充电。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_106',
            'date': '2034-01-14',
            'cause': '106、绝食？坚持不下来。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_107',
            'date': '2034-01-31',
            'cause': '107、酗酒而死？会被当作流浪汉。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_108',
            'date': '2034-02-17',
            'cause': '108、吸毒过量？烧钱。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_109',
            'date': '2034-03-06',
            'cause': '109、暴饮暴食撑死？这个也坚持不了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_110',
            'date': '2034-03-23',
            'cause': '110、憋气把自己憋死？真的会有人这么蠢啊。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_111',
            'date': '2034-04-08',
            'cause': '111、被福尔马林熏死？工伤，谁赔钱。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_112',
            'date': '2034-04-25',
            'cause': '112、防腐剂中毒？这个也是工伤。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_113',
            'date': '2034-05-12',
            'cause': '113、被尸体压死？最倒霉的一集，怪我没收拾好仓库。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_114',
            'date': '2034-05-29',
            'cause': '114、被关进停尸房冷柜冻死？谁想出来的恶作剧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_115',
            'date': '2034-06-15',
            'cause': '115、被火化炉误烧？可能会中途醒来。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_116',
            'date': '2034-07-02',
            'cause': '116、解剖刀割伤感染？死于自己的错误真是可笑。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_117',
            'date': '2034-07-19',
            'cause': '117、被标本柜砸死？还不如被尸体砸死。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_118',
            'date': '2034-08-04',
            'cause': '118、被骨头刺中心脏？很漂亮，但概率太低。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_119',
            'date': '2034-08-21',
            'cause': '119、将自己制作成标本？太难操作，失去意识后就什么也办不了了。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_120',
            'date': '2034-09-07',
            'cause': '120、笑死？很考验笑点。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_121',
            'date': '2034-09-24',
            'cause': '121、气死？如今我更想知道是谁干的。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_122',
            'date': '2034-10-11',
            'cause': '122、吓死？鬼吗。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_123',
            'date': '2034-10-28',
            'cause': '123、社死？话说这不算死吧。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_124',
            'date': '2034-11-13',
            'cause': '124、无聊死？如题所示，太无聊。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_125',
            'date': '2034-11-30',
            'cause': '125、加班猝死？很难。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_126',
            'date': '2034-12-17',
            'cause': '126、老死？太漫长，等不起。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_2',
            'date': '2035-01-03',
            'cause': '127、绝症病死，毫无悬念，无聊，无趣。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_3',
            'date': '2035-03-17',
            'cause': '从双眼中被剖出脑子、被扒下皮肤、被塞入水银、被割成两半、被暴力扭曲躯壳、从脖子处被折断、被利器刺入肠胃里捣弄、被自己折磨得不成人样。很痛，暂不做考虑。X',
            'original': True,
        },
        {
            'id': 'origin_qisi_4',
            'date': '2035-04-27',
            'cause': '被副本机制杀死，这算是以彼之道还施彼身吗？漏洞百出，让人不爽。X',
            'original': True,
        },
    ],
}


def _clean_date(value):
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        return datetime.date.fromisoformat(text).isoformat()
    except ValueError:
        return ""


def _clean_users(records, kind):
    out = []
    if not isinstance(records, list):
        return out
    for rec in records:
        if not isinstance(rec, dict) or rec.get("original"):
            continue
        cause = str(rec.get("cause") or "").strip()
        date = _clean_date(rec.get("date"))
        if kind == DEATH:
            who = str(rec.get("deceased") or "").strip()
            if not who or not cause:
                continue
            out.append({
                "id": str(rec.get("id") or store.new_id()),
                "date": date,
                "deceased": who,
                "cause": cause,
                "original": False,
            })
        else:
            if not cause:
                continue
            out.append({
                "id": str(rec.get("id") or store.new_id()),
                "date": date,
                "cause": cause,
                "original": False,
            })
    return out


def load_data():
    raw = store.load("qi_notebooks.json", {})
    if not isinstance(raw, dict):
        raw = {}
    data = {}
    for kind in ORDER:
        originals = [copy.deepcopy(r) for r in ORIGINAL_RECORDS[kind]]
        for rec in originals:
            rec["original"] = True
        users = _clean_users(raw.get(kind, []), kind)
        data[kind] = originals + users
    return data


def save_data(data):
    to_save = {}
    for kind in ORDER:
        to_save[kind] = [
            {k: v for k, v in rec.items() if k != "original"}
            for rec in data.get(kind, [])
            if not rec.get("original")
        ]
    try:
        store.save("qi_notebooks.json", to_save)
    except OSError:
        pass
