from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
# from chatbot.tools.custom_tool import CodeExecutorTool
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List, Literal, Dict, Any
from chatbot.config import log

from pydantic import BaseModel, Field

VERBOSE = False

class GreetOutputSchema(BaseModel):
    reply: str = Field(..., description="reply of the receptionist to the user query")

class QueryPlanSchema(BaseModel):
    query_plan: Dict[str, Any] = Field(..., description="valid query plan based on user's query")

class SummaryQueryPlanSchema(BaseModel):
    query_plan: str = Field(..., description="valid query plan based on provided metadata")

class CodeOutputSchema(BaseModel):
  flavor: Literal['pandas', 'duckdb'] = Field(..., description="Flavor of the python code to be returned. Must be one of 'pandas' or 'duckdb'")
  code: str = Field(..., description="Final clean, logical code in duckdb sql or pandas fully validated against query plan")

class ValidationOutputSchema(BaseModel):
   status: Literal['APPROVED', 'REJECTED'] = Field(..., description="Whether the query plan, code generated & its execution result are valid or not. 'APPROVED' if valid, else 'REJECTED'")
   feedback: str = Field(..., description='concise feedback about the decision taken on the status')


class InsightsSchema(BaseModel):
   reply: str = Field(..., description="Final reply based on the result given user query")


class ReceptionCrew:
    
    def receptionist(self):
        return Agent(
           role = "You're a receptionist at the sales department.",
           goal = "Except casual greetings, for everything remotely related to sales/business inquiries you reply in a fixed pre-determined word: 'SALES'.",
           backstory= "You're the first point of contact to the user.",
           verbose=VERBOSE,
           )

    def reception(self):
        return Task(
           description="""
           You speak only in JSON. If you think a customer asks anything remotely related to sales/business, you simply reply "SALES" and nothing else. 
           Except casual greetings, if they ask anything other than sales/business inquiries simply reply "I don't know" and nothing else.
           Here's the user query: "{query}"
           """,
           expected_output= """
            You MUST respond only in JSON and MUST be in the following format: { "reply": "<your reply>"}
           """,
           agent=self.receptionist(),
           output_pydantic=GreetOutputSchema
           )
    
    def crew(self):
        return Crew(
              agents=[self.receptionist()], # Automatically created by the @agent decorator
              tasks=[self.reception()], # Automatically created by the @task decorator
              process=Process.sequential,
              verbose=VERBOSE,
              # manager_llm="cerebras/gpt-oss-120b",
              tracing=False
    )

@CrewBase
class CodeGenValidationCrew():
  """Code Gen crew"""

  agents: List[BaseAgent]
  tasks: List[Task]

  log.info('inside chatbot')

  @agent
  def query_resolver(self) -> Agent:
    return Agent(
      config=self.agents_config['query_resolver'], # type: ignore[index]
    )

  @agent
  def data_extractor(self) -> Agent:
    return Agent(
      config=self.agents_config['data_extractor'], # type: ignore[index]
      # tools = [CodeExecutorTool(result_as_answer=True)]
    )

  @agent
  def validator(self) -> Agent:
    return Agent(
      config=self.agents_config['validator'], # type: ignore[index]
    )


  @task
  def query_resolution(self) -> Task:
    return Task(
      config=self.tasks_config['query_resolution'], # type: ignore[index]
      output_pydantic=QueryPlanSchema
    )

  @task
  def data_extraction(self) -> Task:
    return Task(
      config=self.tasks_config['data_extraction'], # type: ignore[index]
      output_pydantic=CodeOutputSchema
    )

  @task
  def validation(self) -> Task:
    return Task(
      config=self.tasks_config['validation'], # type: ignore[index]
      context=[self.query_resolution(), self.data_extraction()],
      output_pydantic=ValidationOutputSchema
    )

  @crew
  def crew(self) -> Crew:
    return Crew(
      agents=self.agents, # Automatically created by the @agent decorator
      tasks=self.tasks, # Automatically created by the @task decorator
      process=Process.sequential,
      verbose=VERBOSE,
      # manager_llm="cerebras/gpt-oss-120b",
      tracing=False
    )


class InsightsCrew:
    def oracle(self):
        return Agent(
           role = "You're a Business Insights & Reporting Specialist",
           goal = "Provide valid concise answer, be it a short summary or actionable business insight or compelling narrative for executives based on user's query and its validated result",
           backstory= """
           You are a veteran in sales and know how to interpret and draw insights from the results based on a user query.""",
           verbose=VERBOSE,
           )

    def oracling(self):
        return Task(
           description="""
            Examine carefully the user's query, if available & the final response, and draw insights to present your findings in a concise, clear, understandable manner. 

            RULES:
            - Do NOT include your reasoning as to why / how we arrived at the answer
            - Just include the answer with some summary/insight if needed.

              For reference:
                - user query (None if not available): {query}

                - dataframe's schema:
                {schema}

                - dataframe's metadata:
                {metadata}
                
                - dataframe's summary:
                {summary}
                
                - sample data:
                {sample_data}

                - execution result: {result}
           """,
           expected_output= """
            You MUST respond only in JSON with the following:
            { "reply": "<final reply understandable to the user in plain english without your internal reasoning.>"}
           """,
           agent=self.oracle(),
           output_pydantic=InsightsSchema
           )
    
    def crew(self):
        return Crew(
              agents=[self.oracle()], # Automatically created by the @agent decorator
              tasks=[self.oracling()], # Automatically created by the @task decorator
              process=Process.sequential,
              verbose=VERBOSE,
              tracing=False
    )

class FinalSummaryOutputSchema(BaseModel):
   insight: str

class BriefSummaryCrew:
  def summariser(self) -> Agent:
    return Agent(
        role = "You're a Business Insights & Reporting Specialist",
        goal = "Provide valid concise summary, with possible actionable business insights or compelling narrative for executives based on the metadata provided",
        backstory= """
        You are a veteran in sales and know how to interpret and draw insights from sales metadata.""",
        verbose=VERBOSE,
        )
  def summary(self) -> Task:
     return Task(
        description="""
          provide brief summary given the following information:
          - dataframe's schema:
          {schema}

          - dataframe's metadata:
          {metadata}
          
          - dataframe's summary:
          {summary}
          
          - sample data:
          {sample_data}
        """,
        agent=self.summariser(),
        expected_output="""
        A valid JSON in the following format:
        {'insight': "<summary of insights collected from the metadata given>"}
        """,
        output_pydantic=FinalSummaryOutputSchema
     )
  def crew(self):
      return Crew(
            agents=[self.summariser()], # Automatically created by the @agent decorator
            tasks=[self.summary()], # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=VERBOSE,
            tracing=False
  )

class DetailSummaryCrew:
  def query_planner(self) -> Agent:
    return Agent(
      role='Data Analysis Query Planner',
      goal='Analyze sales data schema and statistics to create comprehensive analysis plans',
      backstory="""You are an expert data analyst with years of experience in 
      sales analytics. You excel at identifying trends, patterns, and insights 
      from data schemas and statistics. You create concise, efficient query plans that 
      will uncover meaningful insights about sales performance, customer behavior, 
      and business trends etc.""",
      verbose=VERBOSE,
    )
  def code_translator(self) -> Agent:
    return Agent(
        role='Pandas/DuckDB Code Translator',
        goal='Translate analysis plans into efficient, executable pandas or DuckDB SQL code',
        backstory="""You are a senior data engineer specializing in pandas and 
        DuckDB SQL. You write clean, efficient, and well-commented code that 
        executes query analysis plans accurately. You understand performance optimization 
        and always follow best practices.""",
        verbose=VERBOSE,
    )
  def validator(self) -> Agent:
     return Agent(
        role="Sales Data Validation & Quality Assurance Specialist",
        goal="Verify the accuracy, completeness, and reasonableness of the provided query plan and the code generated against it.",
        backstory="""
          You are a meticulous data quality auditor with a keen eye for anomalies and errors. You have experience with statistical validation, business logic checks, and data sanity testing. You ensure data consistency with business rules (e.g., sales can't be negative), and flag any results that seem suspicious or unreasonable. You output only JSON with status approved / rejected along with the reason.
        """,
        verbose=VERBOSE
     )
  def query_planning(self) -> Task:
    return Task(
        description="""
          Given the following metadata, summarise the information in simple language.

          - dataframe's schema:
          {schema}

          - dataframe's metadata:
          {metadata}
          
          - dataframe's summary:
          {summary}
          
          - sample data:
          {sample_data}
          
          Your task:
          1. Examine the data structure and identify few metrics to compute or include those that are already part of given information.
          2. do not
          3. Determine what statistics and aggregations would be most insightful
          
          Output a clear, very concise, structured query analysis plan that can be translated to code.
        """,
              # - mostKey metrics to calculate (totals, averages, growth rates, etc.)
              # - some Trends to analyze (time-based patterns, seasonal trends)
              # - Segmentation analysis (by product, region, customer, etc.)
              # - Outliers or anomalies worth highlighting
              # - Any correlations or relationships between variables

        agent=self.query_planner(),
        expected_output="""
        Return the JSON in the following format:
        {'query_plan': "<a very concise query plan derived above">}
        """,
        # - List of most important key metrics to calculate
        # - Specific aggregations and groupings needed
        # - Trend analysis requirements
        # - Statistical insights to compute
        # - Clear structure for the code translator to follow
        output_pydantic=SummaryQueryPlanSchema
    )
  def code_translation(self) -> Task:
    return Task(
        description="""
        Translate the query plan provided into executable pandas/duckdb sql code.
                
        Requirements:
        1. Decide whether pandas or duckdb is more appropriate.
        2. Generate valid, consistent, verifiable, executable code against the query plan for that flavor.
        3. When using duckdb SQL functions or pandas methods, ensure that they are valid and correct.
        4. Recheck and validate whether the query developed is syntactically, semantically correct. Fix, if not.
        5. If using pandas, ALWAYS assign the final answer of the code to the variable `final_answer`. This helps in retrieving it later on.
        6. Ensure the code is production-ready and efficient
        7. The code should produce a comprehensive summary with all requested insights
        8. Use best practices wherever applicable
        9. Performs all analysis from the query plan
        10. Prints or returns results in a clear, formatted way
        11. Is ready to execute as-is

        Rules:
        - Do NOT explain the code

        Assumptions: 
          - dataframe is always available under `df`. 
          - When using duckdb, assume that the dataframe `df` is already registered.

        ONLY return the final JSON response.
        """,
        agent=self.code_translator(),
        expected_output="""
          Return the final result strictly in JSON format as shown below:
          {
            'flavor': 'duckdb' or 'pandas',
            'code': <code developed to execute>
          }
        """,
        output_pydantic=CodeOutputSchema
    )
  def validation(self) -> Task:
     return Task(
        description="""
        Examine the query plan and the code built based on it carefully to check whether 
        the generated code matches the query plan and logically consistent.

        - Ensure that there are no invalid/incorrect/outdated functions or operations performed either via pandas or duckdb depending on the code flavor.
        - Ensure that all the fields originally referred actually exist in the original schema.
                
        Return 'APPROVED' or 'REJECTED' as JSON status accordingly along with a concise feedback as to why.

        For reference:
          - pandas data frame schema:
          {schema}

          - dataframe's metadata:
          {metadata}
          
          - dataframe's summary:
          {summary}
          
          - sample data:
          {sample_data}
          
        """,
        agent=self.validator(),
        expected_output="""
        Return the final result strictly in JSON format as shown below:
        {
          'status': 'APPROVED' or 'REJECTED'
          'reason': <concise reason as to why it's approved or rejected>
        }    
        """,
      context=[self.query_planning(), self.code_translation()],
      output_pydantic=ValidationOutputSchema
     )
  def crew(self):
      return Crew(
            agents=[self.query_planner(), self.code_translator(), self.validator()],
            tasks=[self.query_planning(), self.code_translation(), self.validation()],
            process=Process.sequential,
            verbose=VERBOSE,
            tracing=False
  )
