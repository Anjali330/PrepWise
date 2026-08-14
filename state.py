"""
state.py  —  PrepWise session state
"""


class PrepWiseSession:
    def __init__(self):
        self.subject: str = ""
        self.topics: list = []
        self.knowledge_text: str = ""
        self.confidence_map: dict = {}   # topic → high/medium/low/none
        self.exam_date: str = ""
        self.daily_hours: float = 2.0
        self.analysis: list = []         # output of gap_analyzer
        self.coverage_pct: float = 0.0
        self.study_plan: str = ""
