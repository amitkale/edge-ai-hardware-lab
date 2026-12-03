# OpenVINO precision experiment

Successful cases: 126/135.

Synchronous host-visible latency includes dispatch and output access. Profiling is enabled for all cases. Throughput uses 2BN² mathematical operations; quantized values are effective Gop/s, not hardware TOPS.

|Device|Format|Hint|N|Batch|Status|Median ms|Gop/s|Total relative L2|
|---|---|---|---:|---:|---|---:|---:|---:|
|CPU|fp32|default|512|1|ok|0.01906950001284713|27.49353678107905|4.092657705675246e-07|
|GPU|fp32|default|512|1|ok|0.11699449999014178|4.481304677093177|0.0010613888965024017|
|NPU|fp32|default|512|1|ok|0.36747550007021346|1.426729128608096|0.00035179367790179057|
|CPU|fp16|default|512|1|ok|0.020281499928387348|25.850553551326417|0.00028698386931232084|
|GPU|fp16|default|512|1|ok|0.06762250006886461|7.753159073771034|0.0010613888965024017|
|NPU|fp16|default|512|1|ok|0.3543265000871543|1.479674819329178|0.00035179367790179057|
|CPU|bf16|default|512|1|ok|0.02056300002095668|25.49666874802677|0.003021202735493261|
|GPU|bf16|default|512|1|ok|0.07968249997247767|6.579713239181615|0.0027502822004344396|
|NPU|bf16|default|512|1|failed||||
|CPU|int8|default|512|1|ok|0.017650500012678094|29.703861059086805|0.005851745460324635|
|GPU|int8|default|512|1|ok|0.06748999999217631|7.768380501715475|0.005626976862746669|
|NPU|int8|default|512|1|ok|0.6279265001012391|0.8349512242523135|0.005642910508341674|
|CPU|int4|default|512|1|ok|0.01737950003644073|30.167035812347372|0.07531226044213898|
|GPU|int4|default|512|1|ok|0.06563499994172162|7.987933274404264|nan|
|NPU|int4|default|512|1|ok|0.3842454999585243|1.3644610022930443|0.07535056326207812|
|CPU|fp32|default|512|32|ok|0.12095750003027206|138.70339578613283|4.009190523031001e-07|
|GPU|fp32|default|512|32|ok|0.12676450000981276|132.349482691931|0.001101829636731856|
|NPU|fp32|default|512|32|ok|0.5983690000448405|28.03824395772968|0.0003585393954549306|
|CPU|fp16|default|512|32|ok|0.12174500000128319|137.80620148526157|0.0002937476902338771|
|GPU|fp16|default|512|32|ok|0.11910499995337887|140.86071958832196|0.001101829636731856|
|NPU|fp16|default|512|32|ok|0.6051870000192139|27.72236680475183|0.00035837079817141454|
|CPU|bf16|default|512|32|ok|0.09096600001612387|184.43392033315976|0.0028787094296501468|
|GPU|bf16|default|512|32|ok|0.12711100009710208|131.98870268649938|0.002570686802122985|
|NPU|bf16|default|512|32|failed||||
|CPU|int8|default|512|32|ok|0.04917900014334009|341.14593527928815|0.00559842986258701|
|GPU|int8|default|512|32|ok|0.09603099999822007|174.70625110965173|0.005599526040252462|
|NPU|int8|default|512|32|ok|0.6096070000012332|27.521363763811863|0.005601069834605907|
|CPU|int4|default|512|32|ok|0.07299300000340736|229.8469168169116|0.07148182028119729|
|GPU|int4|default|512|32|ok|0.12726799991469306|131.8258793353055|0.07133582973636196|
|NPU|int4|default|512|32|ok|0.6660200000396799|25.190258549293493|0.07136921859905411|
|CPU|fp32|default|512|128|ok|0.3998110000793531|167.85146978617513|4.05586251703779e-07|
|GPU|fp32|default|512|128|ok|0.1609639999742285|416.91846630765025|0.0010990445974203718|
|NPU|fp32|default|512|128|ok|0.7486700000072233|89.63744239698735|0.0003588088988069755|
|CPU|fp16|default|512|128|ok|0.4397019999942131|152.62351319958339|0.00029302955790067053|
|GPU|fp16|default|512|128|ok|0.13241100009508955|506.82242375487294|0.0010990445974203718|
|NPU|fp16|default|512|128|ok|0.7330920001322738|91.54221296630075|0.00035862357703923044|
|CPU|bf16|default|512|128|ok|0.2709004999132958|247.72513901406165|0.002870288850695703|
|GPU|bf16|default|512|128|ok|0.14097300004323188|476.04054662538124|0.0025691050224999758|
|NPU|bf16|default|512|128|failed||||
|CPU|int8|default|512|128|ok|0.15186699999958364|441.89234000924483|0.005569539616442353|
|GPU|int8|default|512|128|ok|0.12740649992792896|526.7303005573656|0.005567030953880966|
|NPU|int8|default|512|128|ok|0.6580839999514865|101.97613679248731|0.005572492309372007|
|CPU|int4|default|512|128|ok|0.24015549990963336|279.43921344816994|0.07136292761184171|
|GPU|int4|default|512|128|ok|0.1853349999692|362.09493086115697|0.07124476026831389|
|NPU|int4|default|512|128|ok|0.6639064999944821|101.0817999229677|0.07127088574241262|
|CPU|fp32|default|2048|1|ok|0.23470099995392957|35.741679846471186|4.2056646986396097e-07|
|GPU|fp32|default|2048|1|ok|0.17654450005011313|47.51554422606679|0.0018241749805615055|
|NPU|fp32|default|2048|1|ok|0.9347889999844483|8.973798365341866|0.00037525269794073224|
|CPU|fp16|default|2048|1|ok|0.3580050000664414|23.431538661312484|0.00030818579938063893|
|GPU|fp16|default|2048|1|ok|0.15641549998690607|53.630286005557195|0.0018241749805615055|
|NPU|fp16|default|2048|1|ok|0.5999130000873265|13.983040872224656|0.00037621605171884293|
|CPU|bf16|default|2048|1|ok|0.2999370000225099|27.967899923552096|0.002924260752196149|
|GPU|bf16|default|2048|1|ok|0.165613499916617|50.65171622013599|0.002875886770649222|
|NPU|bf16|default|2048|1|failed||||
|CPU|int8|default|2048|1|ok|0.07937549992220738|105.68258478020705|0.005620186387330473|
|GPU|int8|default|2048|1|ok|0.13011349994940247|64.47146532267672|0.005595408945828553|
|NPU|int8|default|2048|1|ok|0.5110424999656971|16.414697408851655|0.0055812726136302325|
|CPU|int4|default|2048|1|ok|0.05415350005932851|154.90426271265497|0.0705386830124897|
|GPU|int4|default|2048|1|ok|0.13168949988084933|63.69990020153381|1.8564310673213809|
|NPU|int4|default|2048|1|ok|0.42067000015322265|19.941065435958297|0.07037757816380978|
|CPU|fp32|default|2048|32|ok|0.6742400000803173|398.1304223540924|4.0881492024913587e-07|
|GPU|fp32|default|2048|32|ok|0.4621454999096386|580.8461968200189|0.001810154922336713|
|NPU|fp32|default|2048|32|ok|1.0379164998539636|258.62914409566594|0.0003603717407866341|
|CPU|fp16|default|2048|32|ok|0.4273959999636645|628.0719894964419|0.0002946088812402064|
|GPU|fp16|default|2048|32|ok|0.41813099994669756|641.9888887315687|0.001810154922336713|
|NPU|fp16|default|2048|32|ok|0.9387795000748156|285.94090090229616|0.0003600193955604451|
|CPU|bf16|default|2048|32|ok|0.4206055000395281|638.211949141827|0.0028878927084267096|
|GPU|bf16|default|2048|32|ok|0.5124295000769052|523.8485605526483|0.0029543109226591825|
|NPU|bf16|default|2048|32|failed||||
|CPU|int8|default|2048|32|ok|0.14055599990570045|1909.811435869649|0.005546291782671171|
|GPU|int8|default|2048|32|ok|0.2763784999615382|971.260268209562|0.0055697080642409915|
|NPU|int8|default|2048|32|ok|0.8640445000764885|310.67318405040146|0.005551275008326055|
|CPU|int4|default|2048|32|ok|0.7174815000325907|374.1357177680632|0.07155834718874969|
|GPU|int4|default|2048|32|ok|0.4512980000299649|594.8075461938157|0.07147482518993271|
|NPU|int4|default|2048|32|ok|0.8429724999814425|318.43916142686675|0.07147123253172491|
|CPU|fp32|default|2048|128|ok|1.6090390000726984|667.3187063529765|4.0777928356529524e-07|
|GPU|fp32|default|2048|128|ok|0.7875410000224292|1363.4106973089904|0.0018093631975549859|
|NPU|fp32|default|2048|128|ok|1.4183429999548025|757.0396046895683|0.0003604204794092014|
|CPU|fp16|default|2048|128|ok|1.6131524999991598|665.6170597637603|0.0002946159555449084|
|GPU|fp16|default|2048|128|ok|0.7697854999832998|1394.8584690453308|0.0018093631975549859|
|NPU|fp16|default|2048|128|ok|1.1978899999576242|896.3609547103523|0.00036012590248411997|
|CPU|bf16|default|2048|128|ok|1.5236814999752823|704.7022780137572|0.002876282748196103|
|GPU|bf16|default|2048|128|ok|0.8323490001203027|1290.0139530951656|0.002951467668001041|
|NPU|bf16|default|2048|128|failed||||
|CPU|int8|default|2048|128|ok|0.6462924999368624|1661.3867932938972|0.005552183164251186|
|GPU|int8|default|2048|128|ok|0.5963455000710383|1800.5364740273767|0.005566190323803461|
|NPU|int8|default|2048|128|ok|1.2601559999438905|852.0705563817568|0.0055578798554209745|
|CPU|int4|default|2048|128|ok|0.8952670000326179|1199.3537391201503|0.07148892788139803|
|GPU|int4|default|2048|128|ok|0.7756999999628533|1384.2230553711736|0.07139270739850209|
|NPU|int4|default|2048|128|ok|1.349386000015329|795.7262221394043|0.07139342919751275|
|CPU|fp32|default|4096|1|ok|0.8580244999620845|39.10661292478565|4.115580522401932e-07|
|GPU|fp32|default|4096|1|ok|0.4900970000107918|68.46487939991704|0.0024031660184216635|
|NPU|fp32|default|4096|1|ok|1.5491130001237252|21.660415991164015|0.0003669693738485391|
|CPU|fp16|default|4096|1|ok|1.1332655001297098|29.60862392454325|0.00029923584953777196|
|GPU|fp16|default|4096|1|ok|0.4730655000457773|70.92978033010867|0.0024031660184216635|
|NPU|fp16|default|4096|1|ok|1.7806070000006002|18.84437834962386|0.0003652041540792483|
|CPU|bf16|default|4096|1|ok|0.28774200006864703|116.61291014865702|0.002869964551290033|
|GPU|bf16|default|4096|1|ok|0.4901979999658579|68.4507729577376|0.0034330572258249093|
|NPU|bf16|default|4096|1|failed||||
|CPU|int8|default|4096|1|ok|0.054168000019672036|619.4511886688475|0.0055171046583239155|
|GPU|int8|default|4096|1|ok|0.2799315000174829|119.86658163838077|0.005509190149537736|
|NPU|int8|default|4096|1|ok|1.2823384998910115|26.16659485997797|0.005526393113529737|
|CPU|int4|default|4096|1|ok|0.19428799987508683|172.70460358628983|0.07155707060608865|
|GPU|int4|default|4096|1|ok|0.3348140000980493|100.21812705016423|1.375230792076812|
|NPU|int4|default|4096|1|ok|0.938302500003374|35.76078290303963|0.07139684624538525|
|CPU|fp32|default|4096|32|ok|1.9685649999701127|545.443926929668|4.0794785623206887e-07|
|GPU|fp32|default|4096|32|ok|0.744262000011986|1442.6933310886598|0.0024663216371676325|
|NPU|fp32|default|4096|32|ok|1.932768499955273|555.5460077214875|0.00036039806360919663|
|CPU|fp16|default|4096|32|ok|2.0024479999847244|536.2145853516251|0.00029358851305889177|
|GPU|fp16|default|4096|32|ok|0.7096365000052174|1513.0870861238193|0.0024663216371676325|
|NPU|fp16|default|4096|32|ok|1.828238000030069|587.309652234742|0.00036005910354522386|
|CPU|bf16|default|4096|32|ok|1.6523215000461278|649.8383177668659|0.002876866414297908|
|GPU|bf16|default|4096|32|ok|0.7919294999965132|1355.8553179351543|0.0033967938085981354|
|NPU|bf16|default|4096|32|failed||||
|CPU|int8|default|4096|32|ok|0.6164930000522872|1741.6934562256695|0.005555057396120183|
|GPU|int8|default|4096|32|ok|0.4673859999684282|2297.3341607847283|0.005554144234152629|
|NPU|int8|default|4096|32|ok|1.3596549999874696|789.7163795300246|0.005555606687440312|
|CPU|int4|default|4096|32|ok|0.874262000024828|1228.1693862589327|0.07153373575421763|
|GPU|int4|default|4096|32|ok|0.6805749999330146|1577.6980113957795|0.07143943762786992|
|NPU|int4|default|4096|32|ok|1.3329429999657805|805.542190496942|0.0714253856219577|
|CPU|fp32|default|4096|128|ok|5.852407500015033|733.8804237382594|4.093605086560982e-07|
|GPU|fp32|default|4096|128|ok|2.5714535000815886|1670.2488673677074|0.0024664736537148403|
|NPU|fp32|default|4096|128|ok|2.9897310000706057|1436.5731552098066|0.00036013907840758185|
|CPU|fp16|default|4096|128|ok|5.811035499959871|739.1053274463147|0.0002939188526016083|
|GPU|fp16|default|4096|128|ok|2.3267909999731273|1845.8758418996824|0.0024664736537148403|
|NPU|fp16|default|4096|128|ok|2.6346074999992197|1630.2114436405698|0.0003597404053815948|
|CPU|bf16|default|4096|128|ok|6.117422999864175|702.0876758228687|0.0028752930712019516|
|GPU|bf16|default|4096|128|ok|2.512916499995299|1709.1563909935066|0.0033949078871470485|
|NPU|bf16|default|4096|128|failed||||
|CPU|int8|default|4096|128|ok|1.8417359998466054|2332.021145461521|0.005554107612738405|
|GPU|int8|default|4096|128|ok|1.9915415000468784|2156.6044673931738|0.005558741195606026|
|NPU|int8|default|4096|128|ok|2.1934839999175892|1958.057271519357|0.005558666608738264|
|CPU|int4|default|4096|128|ok|2.655832000073133|1617.1833519144775|0.07156706783573126|
|GPU|int4|default|4096|128|ok|2.3959220000051573|1792.6156594374754|0.07148737748162981|
|NPU|int4|default|4096|128|ok|2.2002300000849573|1952.0537833927176|0.07147099619240212|

## Limitations

Graph types and precision hints do not establish accumulator precision. Runtime metadata and profiling are backend reports, not direct hardware measurements. INT8 uses FakeQuantize; INT4 is weight-only decompression and may be expanded or transformed by the compiler. Inspect runtime nodes before claiming integer execution or compressed residency.

Representation error compares the rounded/quantized operands in FP64 with the original FP32 operands multiplied in FP64. Execution error compares output with those represented operands multiplied in FP64; output rounding is included. Errors are not additive scalar quantities.

CPU usage is process CPU time over wall time (100% = one core); system load, CPU counters, temperatures, frequencies, and memory snapshots are contextual observations, not proof of thermal throttling. Peak RSS is cumulative for this process. Accelerator memory is unavailable. Runs are sequential in one process; retained compiler/plugin caches can affect memory and compilation times. No persistent model cache is requested.

Small sample counts and a single run are exploratory. Repeat runs in varied order under idle, thermally stable conditions before drawing performance conclusions. No energy measurements are collected.

- NPU / bf16 / N=512 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=512 / B=32: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=512 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=2048 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=2048 / B=32: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=2048 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=4096 / B=1: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=4096 / B=32: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model






- NPU / bf16 / N=4096 / B=128: RuntimeError: Exception from src/inference/src/cpp/core.cpp:117:
Exception from src/inference/src/dev/plugin.cpp:54:
Exception from src/plugins/intel_npu/src/plugin/src/plugin.cpp:560:
Exception from src/plugins/intel_npu/src/compiler_adapter/src/ze_graph_ext_wrappers.cpp:425:
Compilation failed. Level0 pfnCreate2 result: ZE_RESULT_ERROR_INVALID_ARGUMENT, code 0x78000004 - generic error code for invalid arguments . [NPU_DRV] Driver reports a failure from vclAllocatedExecutableCreate4, return code: 2013265924
[NPU_VCL] Compiler returned msg:
Failed to create a valid MLIR module for the IR model





