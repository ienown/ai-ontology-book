"""独立的验收样例。用随书库检查固定答案，网络仅用模拟响应。"""
from io import BytesIO
import json
import os
import unittest
from unittest.mock import patch

import ask
from engine import Clarify, connect, query
from report import scope,merge,change


# 核算依据：青岚两天节选、独立分组对账、年度账本控制数。不可从待测输出自动回填。
CHECKS = [
    ("2025年12月18日 S01 断面流量",8416),
    ("2025年12月18日 D01 货车 断面车流量",1688),
    ("2025-12-18 青岚段上行 小客车 断面通过量",6728),
    ("2025-12-18 青岚段下行 断面交通量",8341),
    ("2025年12月18日 青岚站 出口车次",12216),
    ("2025-12-18 T01 上行 出口流量",6031),
    ("2025-12-18 G6 下行 出口流量",6185),
    ("2025-12-18 S01 实收通行费",122604),
    ("2025-12-18 S02 实收金额",127251.50),
    ("2025-12-18 S01 业主清分净额",114963.66),
    ("2025-12-01 S01 清分净额",128789.56),
    ("2025-12-18 S01 08:00-08:15 断面流量",96),
    ("2025-12-18 S01 08:00-08:15 出口车次",81),
    ("2025-12-18 S01 08:00-08:15 小客车 通行费实收",971.50),
    ("2025-12-18 S01 08:00-08:15 货车 通行费实收",630),
    ("2025-12-18 S01 08:00-12:00 断面流量",1206),
    ("2025-12-18 S02 08:00-12:00 断面流量",1454),
    ("2025-12-18 青岚段 08:00至12:00 断面流量",2660),
    ("2025-12-18 青岚站 08:00-12:00 出口车次",1932),
    ("2025-12-18 T01 08:00-12:00 出口实收",41483.50),
    ("2025-12-18 G6 08:00-12:00 事件数",2),
    ("2025-12-18 G6 08:00-12:00 工单数",5),
    ("2025-12-11 G6 08:00-12:00 断面流量",4880),
    ("2025-12-11 G6 08:00-12:00 出口车次",3459),
    ("2025-12-11 G6 08:00-12:00 通行费实收",69055.50),
    ("2025-12-11 G6 08:00-12:00 运营事件",0),
    ("2025-12-11 G6 08:00-12:00 新建工单",1),
    ("2025-12-18 青岚段 工单完成率",80),
    ("2025-12-18 G6 病害数",1),
    ("2025-12-18 G6 预警数",2),
    ("2025-12-18 W01 11:00-12:00 预警条数",1),
    ("2025-12-18 W01 12:00-13:00 预警次数",0),
    ("2025-01-28 云源段 预警数",1),
    ("2025-12-18 青岚段 08:00-12:00 降雪量",3.4),
    ("2025-12-18 青岚气象站 08:00-12:00 最高风速",16.2),
    ("2025-12-18 青岚段 08:00-12:00 最低路温",-11.3),
    ("2025-12-18 青岚段 08:00-12:00 最低能见度",876),
    ("2025年10月3日 S04 小客车 免费车次",4352),
    ("2025年10月3日 S04 小客车 通行费实收",0),
    ("上月 工单数",39),
    ("上月 工单办结率",92.31),
    ("2025年12月 设备故障次数",28),
    ("上月 设备故障率",50),
    ("2025年12月 新增病害",35),
    ("上周 东部 设备故障率",37.5),
    ("昨天 全省 断面流量",48052),
    ("昨天 全省 出口车次",34769),
    ("昨天 全省 免费车次",504),
    ("昨日 青岚收费站 出口车次",13646),
    ("昨日 实收通行费",768458.50),
    ("全年 预警次数",6),
    ("2025年7月8日 S06 断面流量",None),
    ("2025-12-18 S03 工单完成率",None),
]
UNCLEAR = [
    "昨日车流量", "上周收费多少钱", "S01 断面流量", "2025年12月18日 S99 断面流量",
    "上月 S01 下行 出口车次", "2025年12月18日 S01 货车 清分净额",
    "昨天 降雪量", "2025-12-18 08:00-09:15 W01 最低路温",
    "2025年12月18日 08:00-12:00 S01 清分净额", "2025年12月18日 10:00-08:00 断面流量",
    "2025年10月 08:00-12:00 事件数", "2024年12月 全省 工单数",
    "昨天 S01 青岚站出口车次 所有车牌号", "昨日 S01 断面流量以及通行费实收",
    "昨日 上月 G6 实收通行费", "昨日 S01 断面流量与上月相比", "2025年2月30日 G6 断面流量"
]


class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = connect()

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_role(self):
        for q in ["昨天 实收金额","昨天 清分净额"]:
            with self.assertRaises(PermissionError):
                ask.answer(self.db,q,"viewer")
        self.assertEqual(ask.answer(self.db,"昨天 出口车次","viewer")["value"],34769)

    def test_readonly(self):
        self.assertEqual(self.db.execute("PRAGMA query_only").fetchone()[0],1)
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(),[])
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0],"ok")

    def test_temporal_union(self):
        alerts,ids,span=scope(self.db)
        self.assertEqual(ids,["S01","S02"])
        self.assertEqual(len(alerts),2)
        self.assertEqual(span,("2025-12-18 08:00","2025-12-18 12:00"))
        self.assertEqual(merge([(4,6),(3,5),(10,14),(1,3)]),[(1,6),(10,14)])
        self.assertIn("基期为零",change(0,2))

    def test_plan_rejected(self):
        self.assertEqual(ask.answer(self.db,"2025 年 12 月 18 日 S01 断面流量")["value"],8416)
        with self.assertRaises(Clarify):
            ask.local_plan(self.db,"昨天 S01 双向 出口车次")
        with patch.dict(ask.METRICS["flow"],{"aliases":["出口车次"]}):
            with self.assertRaises(Clarify):
                ask.local_plan(self.db,"昨天 S01 出口车次")
        base = ask.local_plan(self.db,"昨日 S01 断面流量")
        for altered in [{"metric":"custom"},{"section_ids":["S01","S01"]},{"section_ids":["S03","unknown"]},
                        {"sql":"unapproved"},{"vehicle_type":"小货车"},{"start":"昨日"}]:
            with self.assertRaises(Clarify):
                query(self.db,{**base,**altered},"analyst")

    def test_disallow_network_by_default(self):
        with patch("urllib.request.build_opener") as opener:
            ask.answer(self.db,"昨日 S01 出口车次")
            with self.assertRaises(Clarify):
                ask.answer(self.db,"昨天车流量",cloud=True)
            with self.assertRaises(PermissionError):
                ask.answer(self.db,"昨天 实收通行费",role="viewer",cloud=True)
            opener.assert_not_called()

    @patch.dict(os.environ,{"DASHSCOPE_API_KEY":"offline-demo","QH_WORKSPACE_ID":"demo"})
    def test_comparison(self):
        prompt="2025-12-18 S01 断面流量"
        local=ask.local_plan(self.db,prompt)
        def stub(payload):
            return BytesIO(json.dumps({"choices":[{"message":{"content":json.dumps(payload)}}]}).encode())
        with patch("urllib.request.build_opener") as opener:
            call=opener.return_value.open
            call.return_value=stub(local)
            self.assertEqual(ask.answer(self.db,prompt,cloud=True)["value"],8416)
            call.return_value=stub(dict(local,metric="exit"))
            with self.assertRaises(Clarify):
                ask.answer(self.db,prompt,cloud=True)
            call.return_value=stub(dict(local,metric="paid"))
            with self.assertRaises(PermissionError):
                ask.answer(self.db,prompt,"viewer",cloud=True)
            call.return_value=BytesIO(b"not JSON")
            with self.assertRaises(Clarify):
                ask.answer(self.db,prompt,cloud=True)

    def test_data_gap(self):
        with self.assertRaisesRegex(Clarify,"只能|气象站"):
            ask.answer(self.db,"上周 全省 降雪量")
        self.assertIn("95",ask.answer(self.db,"2025-07-08 S06 断面流量")["reason"])


def verify(prompt,expected):
    def case(self):
        if expected == "clarify":
            with self.assertRaises(ValueError,msg=prompt):
                ask.answer(self.db,prompt)
        else:
            self.assertEqual(ask.answer(self.db,prompt)["value"],expected,prompt)
    case.__doc__ = prompt
    return case


for index,(prompt,target) in enumerate(CHECKS+[(q,"clarify") for q in UNCLEAR],1):
    setattr(Questions, f"test_question_{index:02}",verify(prompt,target))


if __name__ == "__main__":
    print(f"模拟库验收：{len(CHECKS)} 个固定结果或缺数据用例，{len(UNCLEAR)} 个澄清用例，另测权限、时间与云端模拟。")
    unittest.main()
