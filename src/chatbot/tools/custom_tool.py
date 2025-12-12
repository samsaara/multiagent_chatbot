from crewai.tools import BaseTool
from typing import Type, Optional, Literal, List, Union, Dict, Any
from pydantic import BaseModel, Field, model_validator
from chatbot.config import log, DATA_UPLOAD_PATH

import traceback
import pandas as pd

class CodeExecutorOutput(BaseModel):
    code: str = Field(..., description='code to execute')
    code_execution_result: Any = Field(..., description='output of the executed code')


class CodeExecutorTool(BaseTool):
    """
    Tool for executing pandas code against a dataframe.
    
    The dataframe is available as 'df' in the execution context.
    Code must assign output to 'code_execution_result' variable.
    """
    
    name: str = "code_executor"
    description: str = """
        Execute pandas code on a dataframe available as `df`.
        Code must assign output to 'code_execution_result' variable. "
    """

    def _run(
        self,
        code: str,
    ) -> CodeExecutorOutput:
        """
        Executes the provided code and returns the result.

        Args:
            code: pandas code
        
        Returns:
            code: pandas code to execute
            code_execution_result: result of the executed code
        """
        log.info(f'started tool use. {code=}')
        try:
            resp = self._run_pandas(code)
            return CodeExecutorOutput.model_validate(resp)
        except Exception as e:
            return CodeExecutorOutput.model_validate({
                'code': code,
                "code_execution_result": f"Error: {e}. Traceback: {traceback.format_exc()}",
            })

    # -----------------------
    # Internal helpers
    # -----------------------

    def _run_pandas(self, code: str) -> dict:
        df = pd.read_csv(DATA_UPLOAD_PATH)
        exec_context = {
            'df': df,
            'pd': pd,
            'code_execution_result': None
        }
 
        exec(code, exec_context)


        if exec_context['code_execution_result'] is None:
            return {
                'code': code,
                "code_execution_result": "Error: Pandas code must assign the final output to a variable named `code_execution_result`"
            }

        log.info(f'\n\n{code=}\n\n{exec_context["code_execution_result"]=}\n\n\n')
        return {
            'code': code,
            "code_execution_result": str(exec_context['code_execution_result']),
        }


# class CodeExecutorOutput(BaseModel):
#     success: bool = Field(..., description='whether code execution is successful')
#     result: str = Field(..., description='result of the code execution. It could be a simple string, or a pandas dataframe or series in markdown format')
#     error: Optional[str] = Field(None, description='detailed error description if code execution is unsuccessful')
#     # result_type: Literal["string", "dataframe", "series"]
#     row_count: Optional[int] = None
#     df_schema: Optional[Dict[str, Any]] = Field(None, description='`dtypes` of pandas series or dataframe if available')

#     @model_validator(mode="after")
#     def validate_consistency(self):
#         if self.success and self.error:
#             raise ValueError("error must be None when success is True and vice-versa")
#         if self.result and not self.success:
#             raise ValueError("can't have a result despite success being 'False'")

#         # if self.result_type == "string" and not isinstance(self.result, str):
#         #     raise ValueError("result must be str when result_type is 'string'")

#         # if self.result_type == "dataframe" and not isinstance(self.result, pd.DataFrame):
#         #     raise ValueError("result must be DataFrame when result_type is 'dataframe'")

#         # if self.result_type == "series" and not isinstance(self.result, pd.Series):
#         #     raise ValueError("result must be Series when result_type is 'series'")

#         return self

# class CodeExecutorInput(BaseModel):
#     """Input schema for CodeExecutorTool"""
#     flavor: Literal['pandas', 'duckdb'] = Field(..., description='flavor of the code to be executed. Must be one of "duckdb" or "pandas"')
#     code: str = Field(
#         description="Pandas or duckdb sql code to execute. Use 'df' to reference the input dataframe. "
#                    "Must assign final result to 'result' variable."
#     )


# class CodeExecutorTool(BaseTool):
#     """
#     Tool for executing pandas or duckdb sql code against a dataframe.
    
#     The dataframe is available as 'df' in the execution context.
#     Code must assign output to 'result' variable.
    
#     Example:
#         tool = CodeExecutorTool()

#         # pandas flavor
#         output = tool.run(
#             flavor="pandas",
#             code="result = df[df['region'] == 'North'].groupby('category').sum()",
#         )

#         -----------

#         # duckdb flavor
#         output = tool.run(
#             flavor="duckdb",
#             code="result = duckdb.sql('select count(distinct(size)) as sizes from df').to_df(),
#         )
#     """
    
#     # args_schema: type[BaseModel] = CodeExecutorInput
    
#     name: str = "code_executor"
#     description: str = """
#         Execute pandas or duckdb SQL code on a dataframe available as `df`.
#         Code must assign output to 'result' variable. "
#     """

#     def _run(
#         self,
#         flavor: Literal["pandas", "duckdb"],
#         code: str,
#     ) -> CodeExecutorOutput:
#         """
#         Executes the provided code and returns the result.

#         Args:
#             flavor: 'pandas' or 'duckdb'
#             code: pandas code or duckdb SQL
#         """
#         log.info(f'started tool use. {flavor=}, {code=}')
#         try:
#             resp = self._run_pandas(code) if flavor == 'pandas' else self._run_duckdb(code)
#             return CodeExecutorOutput.model_validate(resp)
#         except Exception as e:
#             return CodeExecutorOutput.model_validate({
#                 "success": False,
#                 "error": f"Error: {e}. Traceback: {traceback.format_exc()}",
#             })

#     # -----------------------
#     # Internal helpers
#     # -----------------------

#     def _run_pandas(self, code: str) -> dict:
#         log.info('in pandas')
#         exec_context = {
#             'df': globals().get('df'),
#             'pd': pd,
#             'result': None
#         }

#         exec(code, exec_context)

#         if not exec_context['result']:
#             return {
#                 "success": False,
#                 "error": "Pandas code must assign the final output to a variable named `result`"
#             }

#         return self._format_result(exec_context["result"])

#     def _run_duckdb(self, sql: str) -> dict:
#         df = globals().get('df')
#         log.info(f"\n\nIn duckdb...\n\n{':-:-'*30}{df.shape}\n\n")
#         con = duckdb.connect()
#         con.unregister('df')
#         con.register("df", globals().get('df'))
#         result = con.execute(sql).fetchdf().to_string()
#         log.info(f"\n\n\n{':-:-'*30}{df.shape}\n\n{result}\n\n\n{':-:-'*30}\n\n")
#         con.unregister('df')
#         con.close()
#         return self._format_result(result)

#     def _format_result(self, result: Any) -> dict:

#         if isinstance(result, pd.DataFrame) or isinstance(result, pd.Series):
#             return {
#                 "success": True,
#                 "result": result,
#                 "row_count": len(result),
#                 "df_schema": str(result.dtypes),
#             }

#         return {
#             "success": True,
#             "result": str(result),
#         }


# class CodeExecutorOutput(BaseModel):
#     """Output schema after code execution"""

#     success: bool = Field(
#         ..., 
#         description="whether code execution is success or not"
#     )

#     error: Optional[str] = Field(
#         None, 
#         description="detailed error description if code execution is unsuccessful"
#     )

#     result: Union[str, pd.Series, pd.DataFrame] = Field(
#         ..., 
#         description="result of the executed code. Can be a string or pandas series or DataFrame"
#     )

#     result_type: Literal["string", "dataframe", "series"] = Field(
#         ..., 
#         description="output type of the result. Must be one of 'string', 'series' or 'dataframe'"
#     )

#     row_count: Optional[int] = Field(
#         None, 
#         description="no. of rows of the pandas dataframe or series received"
#     )

#     columns: Optional[List[str]] = Field(
#         None, 
#         description="List of column name(s) if received a dataframe or series as a result"
#     )