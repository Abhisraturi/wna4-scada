"""Explicit WNA-4 web bindings. Preserve the original Studio project."""
CORRECTIONS = {
    'numeric14': ('N20_MAX_VALUE_A-1', 'NO_MAX_VALUE_A-1'),
    'numeric11': ('NO2_MIN_VALUE_A-1', 'N2O_MIN_VALUE_A-1'),
    'numeric12': ('NO2_MAX_VALUE_A-1', 'N20_MAX_VALUE_A-1'),
}

def value_tag(widget):
    tag = widget.find('dataLinks/dataLink').get('tag')
    if widget.get('id') in CORRECTIONS:
        old, new = CORRECTIONS[widget.get('id')]
        if tag not in (old, new):
            raise ValueError('Review changed binding for '+widget.get('id'))
        return new
    return tag

# Human-readable register numbers, checked against tag-map.json at startup.
VALUES = {
    'NO_MIN_VALUE_A-1': 400104, 'NO_MAX_VALUE_A-1': 400106, 'EXPECTED NO VALUE_A-1': 400126,
    'N20_LOW_SPAN_MIN_VALUE_A1': 400146, 'N20_LOW_SPAN_MAX_VALUE_A1': 400148,
    'N2O_LOW_SPAN_EXPECTED_VALUE_A-1': 400134,
    'N20_MID_SPAN_MIN_VALUE_A1': 400138, 'N20_MID_SPAN_MAX_VALUE_A1': 400140,
    'N2O_MID_SPAN_EXPECTED_VALUE_A-1': 400112,
    'N2O_MIN_VALUE_A-1': 400100, 'N20_MAX_VALUE_A-1': 400102, 'EXPECTED_N20_VALUE_A-1': 400124,
}
MAINTENANCE = 'Maintaince_2'
MODES = ('Stack_Flow_Meter_Validation_Bit', 'Stack_Flow_Measure_Mode')
COILS = {MODES[0]: 1, MODES[1]: 2, MAINTENANCE: 4}
WRITABLE = {**VALUES, **COILS}


# PLC coil numbers are one-based in the supplied WNA-4 register sheet.
VALIDATION = {
    'BtnStd4': ('VALIDATION_MODE_BIT',43,None,None),
    'BtnStd9': ('ZERO_CAL_HMI',39,'ZERO_CAL_ON',40),
    'BtnStd2': ('LOW_POINT_VALIDATION_HMI',45,'N2O_LOW_VAL_ON',46),
    'BtnStd12': ('MID_POINT_VALIDATION_HMI',47,'N2O_MID_VAL_ON',48),
    'BtnStd15': ('HIGH_POINT_VALIDATION_HMI',49,'N2O_HIGH_VAL_ON',50),
    'BtnStd11': ('PRB1_MEAS_BIT',35,'PRB1_MEAS',36),
}
PLC_COMMANDS={cmd:coil for cmd,coil,_,_ in VALIDATION.values()}
VALIDATE='VALIDATION_MODE_BIT'
MEASURE='PRB1_MEAS_BIT'
PULSES={t:c for t,c in PLC_COMMANDS.items() if t!=VALIDATE}
POINTS=set(PULSES)-{MEASURE}
PLC_BITS={**PLC_COMMANDS,**{flag:addr for _,_,flag,addr in VALIDATION.values() if flag}}


# WNA-4 flow meter on prot6. Coil and discrete input numbers are one-based.
DRIFT = {
    'ZERO_DRIFT_CYCLE_CMD': (1, 'ZERO_DRIFT_CYCLE', 100001),
    'MID_DRIFT_CYCLE_CMD': (2, 'MID_DRIFT_CYCLE', 100002),
    'SPAN_DRIFT_CYCLE_CMD': (3, 'SPAN_DRIFT_CYCLE', 100003),
    'DRIFT_CHECK_CYCLE_CMD': (4, 'DRIFT_CYCLE_CHECK', 100004),
}
FLOW_PULSES={tag:item[0] for tag,item in DRIFT.items()}
FLOW_INPUTS=tuple(item[1] for item in DRIFT.values())

def destination(tag):
    if tag in FLOW_PULSES:
        return 'flow'
    return 'plc' if tag in PLC_COMMANDS else 'server'

