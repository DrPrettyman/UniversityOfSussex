import pandas as pd
import numpy as np
import re
from functools import reduce

IND_VARS_KEY = {
    'exposure_time': 'length of exposure (days)', 
    'oven': 'Oven', 
    'analyst': 'Analyst',
    'temperature': 'T (° C)', 
    'humidity': '%RH'
}

DEP_VARS_KEY = {
    'assay': 'Assay (mg/tablet)', 
    'imp_a': 'Imp RRT 0.92 (%)', 
    'imp_b': 'IMP RRT 1.23 (%)'
}


def get_ind_vars(frames):
    """Get the independent variables from the frames"""
    
    frames_ind = []
    for frame_name, frame in frames.items():
        _df = frame[list(IND_VARS_KEY.values())].copy()
        _df.columns = _df.columns.droplevel(1)
        _df.rename(columns={v: k for k, v in IND_VARS_KEY.items()}, inplace=True)
        _df = _df.reset_index().rename(columns={'index': 'test'})
        _df.insert(0, 'lot', frame_name)
        frames_ind.append(_df)
    df = pd.concat(frames_ind)

    def _rename_oven(s: str):
        if m := re.match(r'[oO]ven\s*(\d+)', s.strip()):
            return int(m.group(1))
        return -1

    def _rename_temp(x: str | int) -> int:
        if isinstance(x, int):
            return x 
        if m := re.match(r'(\d+)', x):
            return int(m.group(1))
        return np.nan
        
    df['oven'] = df['oven'].apply(_rename_oven)
    df['temperature'] = df['temperature'].apply(_rename_temp)
    df['humidity'] = df['humidity'].apply(_rename_temp)
    
    return df


def get_dep_vars(frames):
    """Get the dependent variables from the frames"""
    
    frames_dep = []
    for frame_name, frame in frames.items():
        _new_frames = []
        for k, v in DEP_VARS_KEY.items():
            _var_frame = frame[v].copy()
            for c in _var_frame.columns:
                if c.startswith('S'):
                    _var_frame.rename(columns={c: c.replace('S', 's')}, inplace=True)
            _sample_frames = []
            for sample in (1, 2):
                _col = f"sample {sample}"
                _df = _var_frame[_col].reset_index().rename(
                    columns={_col: k, 'index': 'test'}
                )
                _df['sample'] = sample
                _sample_frames.append(_df)
            _new_frames.append(pd.concat(_sample_frames, axis=0))
        _merged = reduce(
            lambda left, right: pd.merge(left, right, on=['test', 'sample'], how="outer"), 
            _new_frames
        )
        _merged['lot'] = frame_name
        frames_dep.append(_merged)
    df = pd.concat(frames_dep)   
    
    return df[['lot', 'test', 'sample'] + list(DEP_VARS_KEY.keys())].copy()


def get_data():
    # Load the spreadsheets
    xls = pd.ExcelFile("../data/KTP_task_datasets.xls")
    frames = {
        "A014": pd.read_excel(xls, sheet_name="Lot A014", header=[0,1]),
        "B025": pd.read_excel(xls, sheet_name="Lot B025", header=[0,1])
    }

    assert all(frames["A014"].columns == frames["B025"].columns)
    assert len(frames["A014"]) == len(frames["B025"])
    
    # Process the data by combining the two sheets (`frames`)
    df_ind = get_ind_vars(frames)
    df_dep = get_dep_vars(frames)
    df = pd.merge(df_ind, df_dep, how='left', on=['lot', 'test'])
    
    # Create a boolean "control" column
    df['control'] = df.isna().any(axis=1)
    
    # Calculate the means of the controls to use as a baseline for 
    # the increase in impurities and decay of the assay.
    df_control = df[df['temperature'].isna()]
    df_control = df_control[['lot', 'assay', 'imp_a', 'imp_b']].groupby('lot').mean()
    controls = {lot: df_control.loc[lot].to_dict() for lot in ('A014', 'B025')}
    
    # Calculate the assay decay factor
    df['assay_dec'] = df.apply(
        lambda _df: (controls[_df['lot']]['assay'] - _df['assay']) / controls[_df['lot']]['assay'],
        axis=1
    )
    
    # Calculate the impurity increase factors
    for _dv in ['imp_a', 'imp_b']:
        df[f'{_dv}_inc'] = df.apply(
            lambda _df: (_df[_dv] - controls[_df['lot']][_dv]), axis=1
        )
        
    # For the IVs (exposure, temp, humidity), calculate a normalized version 
    # (std=1, mean=0)
    ivs = ['exposure_time', 'temperature', 'humidity']

    df[[_col+'_norm' for _col in ivs]] = df.groupby(['lot', 'control'])[ivs].transform(
        lambda x: (x - x.mean()) / x.std()
    )

    # Combine into an "environment coefficient" by taking the square root of 
    # the sum of squares of the normalized values
    df['environment_coef'] = (df[[_col+'_norm' for _col in ivs]]**2).sum(axis=1).apply(np.sqrt)

    # for the increase/decay factors, calculate a standardised version of each 
    # by dividing by the maximum value, so that all increase/decay factors are 
    # in the [0, 1] range.
    dvs = ['assay_dec', 'imp_a_inc', 'imp_b_inc']
    df[[_col+'_norm' for _col in dvs]] = df.groupby(['lot', 'control'])[dvs].transform(
        lambda x: x / x.max()
    )

    # Create a "degradation coefficient" by combining the three measurements
    # Note: could also use Mahalanobis Distance
    df['degradation_coef'] = (df[[_col+'_norm' for _col in dvs]]**2).sum(axis=1).apply(np.sqrt)
    
    # create a mapping key for our new column names to the original
    vars_key_map = dict()
    for k, v in IND_VARS_KEY.items():
        vars_key_map[v] = k
    for k, v in DEP_VARS_KEY.items():
        vars_key_map[v] = k
        
    # return the dataframe and name mapping key
    return df, vars_key_map