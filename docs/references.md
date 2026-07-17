# 数据、论文与计算口径来源

## 1. I-BLEND 数据集

- Rashid, H., Singh, P. & Singh, A. *I-BLEND, a campus scale commercial and residential buildings electrical energy dataset*. Figshare Collection (2019). DOI: [10.6084/m9.figshare.c.3893581.v1](https://doi.org/10.6084/m9.figshare.c.3893581.v1).
- Energy dataset of IIITD. Figshare. DOI: [10.6084/m9.figshare.6007637.v1](https://doi.org/10.6084/m9.figshare.6007637.v1). 数据许可：CC0 1.0。
- Occupancy dataset of IIITD. Figshare. DOI: [10.6084/m9.figshare.6007652.v1](https://doi.org/10.6084/m9.figshare.6007652.v1). 数据许可：CC0 1.0。
- IIITD semester calendar. Figshare. DOI: [10.6084/m9.figshare.6007634.v1](https://doi.org/10.6084/m9.figshare.6007634.v1). 数据许可：CC0 1.0。

## 2. 数据说明论文

- Rashid, H., Singh, P. & Singh, A. I-BLEND, a campus-scale commercial and residential buildings electrical energy dataset. *Scientific Data* **6**, 190015 (2019). [https://doi.org/10.1038/sdata.2019.15](https://doi.org/10.1038/sdata.2019.15). 论文许可：CC BY 4.0。

论文说明：数据覆盖 7 栋楼；能耗为一分钟粒度的功率、电流、电压、频率和功率因数；占用数据由 Wi-Fi SNMP 日志推导并以 10 分钟粒度发布；时区为 Asia/Kolkata。论文同时指出占用指标可能因一人多设备而高估、未连接 Wi-Fi 而低估，且部分时段存在采集缺口。

## 3. 电力二氧化碳排放因子

- 生态环境部、国家统计局：《关于发布 2022 年电力二氧化碳排放因子的公告》及附件。来源：[生态环境部官方页面](https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/202412/t20241226_1099413.html)。

项目使用湖南 2022 因子 `0.4900 kgCO₂/kWh` 进行“目标地区迁移情景”换算。该值不用于声称 IIIT-D 2017 年的实际碳排，也不等同于目标学校的正式温室气体核算结果。

## 4. 可复现文件

- 导入脚本：`backend/import_iblend.py`
- 数据来源与处理元数据：`backend/data/iblend/dataset_metadata.json`
- 数据质量结果：`backend/data/iblend/data_quality.json`
- 质量核验说明：`docs/10_iblend_validation.md`
