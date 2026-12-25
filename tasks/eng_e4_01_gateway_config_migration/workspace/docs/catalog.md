# 目录 v2
C1 必填 models 为有序数组（可空），每项为对象：必填 id 和至少含一个供应商名的字符串数组 chain，可缺省字符串数组 aka（默认空）。
所有名称按 v1 去空白且不得为空，链按首次去重。id 与所有别名全局互斥且各自不可重复，包括同条记录内；去空白后再检查冲突。
C2 可选 limits 对象的 burst、per_second 分别继承旧 capacity、refill 的校验和缺省。
各级未知字段忽略。任何 v2 格式错误均抛 ValueError。
C3 dump 只含 version=2、models、limits；每项仅含 id、chain、aka，保持路由插入序和链序，
aka 按 Python 字符串升序。limits 仅含 burst 和 per_second；不省略空数组或默认值。
