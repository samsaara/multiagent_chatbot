import duckdb
import pandas as pd


def get_metadata(df):
    metadata = ""
    for col in df.columns:
        metadata += f"""
            column: {col}, 
            nunique: {df[col].nunique()},
            num_nulls: {df[col].isnull().sum()},
            samples: {df[col].unique()[:5]}
        """ + '\n' + "*"*50 + '\n'
    return metadata

def get_df_details(df):
    return {
        'summary': df.describe(include='all').to_string(),
        'sample_data': df.sample(5).to_string(index=False) if len(df.columns) <= 10 else df.sample().to_string(index=False),
        'metadata': get_metadata(df),
        'schema': df.dtypes.to_string(),
    }

def exec_code(df, code_schema):
    dc = code_schema.model_dump()
    flavor, code = dc['flavor'], dc['code']
    if flavor == 'duckdb':
        return duckdb.sql(code).to_df().to_string()
    else:
        exec_context = {
            'df': df,
            'pd': pd,
            'final_answer': None
        }
        exec(code, exec_context)
        return str(exec_context.get('final_answer', "No Answer"))

