import pandas as pd
import click
from pathlib import Path
from time import sleep

from chatbot.config import DATA_UPLOAD_PATH
from chatbot.crew import ReceptionCrew, CodeGenValidationCrew, InsightsCrew, BriefSummaryCrew
from chatbot.config import log
from chatbot.utils import get_df_details, exec_code

def run_chatbot(df, inputs):
    messages = []
    while True:
        user_query = input('Enter query ("quit" to exit):  ')
        user_query = user_query.strip() #.lower()
        if user_query.lower() == 'quit':
            break
        resp_greet = ReceptionCrew().crew().kickoff(inputs={'query': user_query}).pydantic.reply
        sales_query = 'SALES' in resp_greet
        if not sales_query:
            print(resp_greet)
            continue
        inputs['query'] = user_query
        CODE_NOT_EXECUTED = True
        REJECT_COUNTER, EXCEPTION_COUNTER = 1, 1
        while CODE_NOT_EXECUTED:
            try:
                resp_valid = CodeGenValidationCrew().crew().kickoff(inputs=inputs)
                status = resp_valid.pydantic.status
                if status != 'APPROVED':
                    log.info(f'reject reason: {resp_valid.pydantic.feedback}')
                    REJECT_COUNTER += 1
                    sleep(1)
                    if not REJECT_COUNTER%3:
                        print("I didn't understand. Please rephrase your query!")
                        break
                    continue
                code_gen_schema = resp_valid.tasks_output[1].pydantic
                resp_code_result = exec_code(df, code_gen_schema)
                insights_inputs = {
                    **inputs,
                    'result': resp_code_result
                }
                resp_final = InsightsCrew().crew().kickoff(inputs=insights_inputs)
                insights = resp_final.pydantic.reply
                messages.append([
                    {
                        'role': 'user',
                        'content': user_query
                    },
                    {
                        'role': 'assistant',
                        'content': insights
                    }
                ])
                print(insights)
                CODE_NOT_EXECUTED = False
            except Exception as e:
                log.exception(f"\n\n{'-'*10}\n\nError fetching response. {e}\n\n{'-'*10}")
                EXCEPTION_COUNTER += 1
                sleep(1)
                if not EXCEPTION_COUNTER%3:
                    print("Error fetching response. Please try again!")
                    break
        
    log.debug(f"\n\n{'::'*10}{messages}\n\n{'::'*10}\n\n")


@click.command(context_settings=dict(show_default=True))
@click.option('--csv', type=click.Path(exists=True), help='cleaned csv to analyse')
@click.option('--summary/--no-summary', default=False, help='provide summary of the file attached')
def run_workflow(csv:Path, summary:bool):
    if csv is None:
        return "Please provide 'csv' path"
    log.debug(f'reading and saving csv to "{DATA_UPLOAD_PATH}"')
    df = pd.read_csv(csv)
    df.to_csv(DATA_UPLOAD_PATH)

    log.debug("getting dataframe metadata")
    inputs = get_df_details(df)
    if summary:
        log.debug('kicking off summary crew')
        resp = BriefSummaryCrew().crew().kickoff(inputs=inputs)
        print(resp.pydantic.insight)
    else:
        log.debug('starting chatbot...')
        run_chatbot(df, inputs)

if __name__ == "__main__":
    run_workflow()