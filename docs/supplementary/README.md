# 补充资料

来自用户提供文档《2501黄琰奇.docx》的整理稿，已清理脚注编号、错位段落与零宽字符。

| 文件 | 主题 | 对应名录条目 |
| --- | --- | --- |
| `duanwu.txt` | 屈原故里端午习俗 | `ich-14914` |
| `aijiu.txt` | 针灸（蕲春艾灸疗法） | 蕲春艾灸疗法条目 |
| `paozhi.txt` | 中药炮制技艺（汉派彭银亭） | 汉派彭银亭条目 |

## 导入方式

```bash
for f in docs/supplementary/*.txt; do
  curl -s -F "files=@$f" http://127.0.0.1:8000/api/materials
done
```

导入后建议用 SQL 修正标题（默认取文件名）：

```sql
UPDATE materials SET title = '屈原故里端午习俗 · 补充资料' WHERE source_name = 'duanwu.txt';
```

## 来源说明

- 这些是**用户整理稿**，非官方档案原文
- 每份文件头部已标注来源与「细节待核对」
- 已排除文档中的太极拳部分：属河南温县项目，不在湖北 145 项名录内
