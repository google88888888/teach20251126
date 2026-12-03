import os
import time
import hashlib
import shutil
from datetime import datetime,date, timedelta
from openpyxl import load_workbook

BASE_NAME = "夜市早市合同台账"
CHECK_INTERVAL = 1  # 轮询间隔（秒）

# 根据日期生成台账文件名，如：./夜市早市合同台账2026-11-17.xlsx
def build_filename(day: date) -> str:
    # 把日期对象格式化成字符串：
    # %Y：四位年份，如 2026
    # %m：两位月份，如 11
    # %d：两位日期，如 17
    return f"./{BASE_NAME}{day.strftime('%Y-%m-%d')}.xlsx"

# 程序启动时检查今天的台账文件是否存在，若不存在则复制昨天的台账文件并重命名为今天的
def prepare_today_file() -> str:

    today = date.today()
    today_file = build_filename(today)
    if os.path.exists(today_file):
        print(f"今天的台账文件已存在:{today_file}")
        return today_file

    # 昨天的台账文件名，如：./夜市早市合同台账2026-11-16.xlsx
    # timedelta(days=1)为1天的时间间隔
    yesterday_file = build_filename(today - timedelta(days=1))
    if not os.path.exists(yesterday_file):
        print(f"找不到文件:{yesterday_file}，无法复制出今天的台账")
        return ""

    # 复制昨天的台账文件，并将文件名改成今天的
    # shutil 是 Python 标准库中的一个模块，名字来自 shell utilities，主要用来做文件和目录的高级操作。比 os 模块更方便
    # shutil.copy2 在复制文件内容的同时，还会保留文件的元数据，如：
    #     修改时间
    #     访问时间
    #     文件权限等
    # shutil.copy 只复制文件内容和权限，不会保留文件的元数据。
    shutil.copy2(yesterday_file, today_file)
    print(f"已复制{yesterday_file}并重命名为{today_file}")
    return today_file


def get_file_signature(path: str) -> tuple:
    stat = os.stat(path)
    # 获取文件最后修改时间
    mtime = stat.st_mtime
    # 获取文件大小
    size = stat.st_size
    # 以只读（read）模式，二进制（binary）模式，返回bytes
    with open(path, "rb") as f:
        # 获取文件的bytes
        readBinaryBytes=f.read()
        # 获取 MD5 摘要
        md5Origin = hashlib.md5(readBinaryBytes)
        # 将 MD5 摘要转成 32 个字符的十六进制字符串
        md5Hex=md5Origin.hexdigest()
    return mtime, size, md5Hex

columnNotNeedClear={
    '序号':1,
    '基本区域':2,
    '摊号':3,
    '方案_租金':4,
}
columnNeedClear={
    '档主名':5,
    '空档':6,
    '备注':7,
    '连档说明':8,
    '经营项目':9,
    '签约日':10,
    '起租日':11,
    '到期日':12,
    '月份':13,
    '保证金':14,
    '管理费':15,
    '档主身份证':16,
    '档主联系电话':17,
    '押金收费日期':18,
    '押金收款方式_民生':19,
    '押金收款方式_现金':20,
    '押金收款方式_李文州':21,
    '押金收款方式_陈龙炎':22,
    '押金收款方式_合计':23,
    '租金收费日期':24,
    '租金收款方式_民生':25,
    '租金收款方式_现金':26,
    '租金收款方式_李文州':27,
    '租金收款方式_陈龙炎':28,
    '租金收款方式_合计':29,
    '未交合计':30,
}

# 合并columnNotNeedClear和columnNeedClear
columnAll = {**columnNotNeedClear, **columnNeedClear}

# 需要计算表合计的列
sumColumnNames = [
    '方案_租金',
    '保证金',
    '管理费',
    '押金收款方式_民生',
    '押金收款方式_现金',
    '押金收款方式_李文州',
    '押金收款方式_陈龙炎',
    '押金收款方式_合计',
    '租金收款方式_民生',
    '租金收款方式_现金',
    '租金收款方式_李文州',
    '租金收款方式_陈龙炎',
    '租金收款方式_合计',
    '未交合计',
]

def toNumber(value):
    if isinstance(value, (int, float)):
        return value
    return 0

def clear_file(file_path):
    wbChild = load_workbook(file_path)
    wsChild = wbChild.worksheets[0]

    last_row = wsChild.max_row
    last_col = wsChild.max_column

    for rowIndexFrom1 in range(3,last_row+1):
        target=wsChild.cell(row=rowIndexFrom1, column=columnNeedClear['到期日']).value
        if target:
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            if target < today:

                linkNote = wsChild.cell(row=rowIndexFrom1, column=columnNeedClear['连档说明']).value

                # 当前行 columnNeedClear 列全部置 None
                for k, v in columnNeedClear.items():
                    wsChild.cell(row=rowIndexFrom1, column=v).value=None

                # ===== 连档处理 =====
                # 如果当前行的“连档说明”列不为空，例如 'A003/A004'
                if linkNote:
                    # 以'/'分割连档说明，得到连档号列表 ['A003', 'A004']
                    for linkNumber in str(linkNote).split('/'):
                        linkNumber = linkNumber.strip()
                        # 空的连档号（比如 'A003//A004' 或者末尾多写了一个'/'）直接跳过
                        if not linkNumber:
                            continue
                        # 拿着连档号去其他数据行里匹配“摊号”列：
                        #   1) 完全匹配：摊号 == 连档号
                        #   2) 或者：摊号 == '主通道' + 连档号
                        for matchedRowIndex in range(3, last_row + 1):
                            # 跳过本行：连档号里可能包含本行自己的摊号（本行已经清空过了）
                            if matchedRowIndex == rowIndexFrom1:
                                continue
                            stallNumberValue = wsChild.cell(row=matchedRowIndex, column=columnNotNeedClear['摊号']).value
                            if stallNumberValue is None:
                                continue
                            stallNumberText = str(stallNumberValue).strip()
                            if stallNumberText == linkNumber or stallNumberText == '主通道' + linkNumber:
                                # 匹配到了对应的行：那一行的 columnNeedClear 列也全部置 None
                                for clearColumnName, clearColumnIndex in columnNeedClear.items():
                                    wsChild.cell(row=matchedRowIndex, column=clearColumnIndex).value = None

    collectInformation(file_path)
    wbChild.save(file_path)
    wbChild.close()


# 把“到期日”单元格的值统一转换成 date 对象，方便做日期计算
def parse_expire_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        # 依次尝试几种常见的日期写法：2026-12-12 / 2026/12/12 / 2026.12.12 / 2026年12月12日
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y年%m月%d日"):
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                # 当前格式匹配不上，就换下一种格式继续试
                continue
    # 空值或者识别不了的格式，返回 None
    return None


def collectInformation(file_path):
    try:
        # read_only=True 只读模式
        # data_only=True：公式单元格直接读取 Excel 上次保存时算好的结果，而不是 "=SUM(...)" 这样的公式字符串
        wbChild = load_workbook(file_path, read_only=True, data_only=True)
    except PermissionError:
        # Excel 正在保存文件的一瞬间会把文件短暂锁住，下一轮再检查
        print(f"文件被占用，本次统计跳过：{file_path}")
        return

    wsChild = wbChild.worksheets[0]

    today = date.today()

    # ================= 统计用的计数器 =================
    stallTotal = 0        # 摊位总数：摊号不为空的行
    temporaryTotal = 0    # 临时摊贩：起租日和到期日是同一天
    signedTotal = 0       # 已签合同：起租日和到期日不是同一天，且签约日不为空
    unsignedTotal = 0     # 未签合同：起租日和到期日不是同一天，但签约日为空
    vacantTotal = 0       # 空置可租：起租日和到期日都为空

    # 合计行各列的总和（自己算，不依赖文件里公式的计算结果）
    totals = {}
    for name in sumColumnNames:
        totals[name] = 0

    # iter_rows(values_only=True) 按行批量读取，返回“整行所有单元格的值”组成的元组
    # min_row=3 表示从第 3 行开始（前两行是表头）
    for rowTuple in wsChild.iter_rows(min_row=3, values_only=True):
        # 元组不能修改，先转成列表，方便把算出来的合计值填回去
        row = list(rowTuple)

        # 列号从 1 开始数，元组下标从 0 开始数，所以用列号取值时都要减 1

        # 押金收款方式_合计 = 民生 + 现金 + 李文州 + 陈龙炎
        depositTotal = (
            toNumber(row[columnNeedClear['押金收款方式_民生'] - 1])+ 
            toNumber(row[columnNeedClear['押金收款方式_现金'] - 1])+ 
            toNumber(row[columnNeedClear['押金收款方式_李文州'] - 1])+ 
            toNumber(row[columnNeedClear['押金收款方式_陈龙炎'] - 1])
        )
        # 租金收款方式_合计 = 民生 + 现金 + 李文州 + 陈龙炎
        rentTotal = (
            toNumber(row[columnNeedClear['租金收款方式_民生'] - 1])+ 
            toNumber(row[columnNeedClear['租金收款方式_现金'] - 1])+ 
            toNumber(row[columnNeedClear['租金收款方式_李文州'] - 1])+ 
            toNumber(row[columnNeedClear['租金收款方式_陈龙炎'] - 1])
        )
        # 未交合计 = 保证金 + 管理费 - 押金合计 - 租金合计
        unpaidTotal = (
            toNumber(row[columnNeedClear['保证金'] - 1])+ 
            toNumber(row[columnNeedClear['管理费'] - 1])- depositTotal - rentTotal
        )
        row[columnNeedClear['押金收款方式_合计'] - 1] = depositTotal
        row[columnNeedClear['租金收款方式_合计'] - 1] = rentTotal
        row[columnNeedClear['未交合计'] - 1] = unpaidTotal

        if row[columnNotNeedClear['序号'] - 1] == '合计':
            for name in sumColumnNames:
                row[columnAll[name] - 1] = totals[name]
        else:
            for name in sumColumnNames:
                totals[name] =totals[name]+ toNumber(row[columnAll[name] - 1])
        
        area = row[columnNotNeedClear['基本区域'] - 1]
        stallNumber = row[columnNotNeedClear['摊号'] - 1]
        name = row[columnNeedClear['档主名'] - 1]
        id = row[columnNeedClear['档主身份证'] - 1]
        phone = row[columnNeedClear['档主联系电话'] - 1]
        startDay = row[columnNeedClear['起租日'] - 1]
        expireDay = row[columnNeedClear['到期日'] - 1]
        signDay = row[columnNeedClear['签约日'] - 1]

        startDate = parse_expire_date(startDay)
        expireDate = parse_expire_date(expireDay)
        if name and not id:
            print(f'基本区域：{area} 摊号：{stallNumber} 的 {name} 需要核实档主身份证')

        if name and not phone:
            print(f'基本区域：{area} 摊号：{stallNumber} 的 {name} 需要核实档主联系电话')

        
        if expireDate and (expireDate - today).days <= 15:
            print(f'基本区域：{area} 摊号：{stallNumber} 的 {name} 还剩15天合同到期')

        if stallNumber is not None and str(stallNumber).strip() != "":
            stallTotal += 1

            if startDate is None and expireDate is None:
                # 起租日和到期日都为空：空置可租
                vacantTotal += 1
            elif startDate == expireDate:
                # 起租日和到期日是同一天：临时摊贩
                temporaryTotal += 1
            elif signDay is not None and str(signDay).strip() != "":
                # 起租日和到期日不是同一天，并且签约日不为空：已签合同
                signedTotal += 1
            else:
                # 起租日和到期日不是同一天，但签约日为空：未签合同
                unsignedTotal += 1

    print("========== 摊位统计结果 ==========")
    print(f"摊位总数：{stallTotal}")
    print(f"临时摊贩总数：{temporaryTotal}")
    print(f"已签合同总数：{signedTotal}")
    print(f"未签合同总数：{unsignedTotal}")
    print(f"空置可租总数：{vacantTotal}")
    print(f"押金收款总和：{totals['押金收款方式_合计']}")
    print(f"租金收款总和{totals['租金收款方式_合计']}")
    print(f"未交合计总和{totals['未交合计']}")

    print('totals各项值：',totals)

    wbChild.close()

def main():
    file_path = prepare_today_file()
    if not file_path:
        return

    clear_file(file_path)

    print(f"开始监听:{file_path}，按 Ctrl+C 退出")

    last_sig = get_file_signature(file_path)

    while True:
        time.sleep(CHECK_INTERVAL)
        try:
            current_sig = get_file_signature(file_path)
        except (FileNotFoundError, PermissionError):
            continue

        if current_sig != last_sig:
            print("文件已经被修改")
            collectInformation(file_path)
            last_sig = current_sig


if __name__ == "__main__":
    main()

