"""
  - `add_todo()` : 새로운 할 일을 등록합니다.
  - `show_todos()` : 전체 할 일 목록을 출력합니다.
  - `complete_todo(todo_id)` : 선택한 할 일을 완료 처리합니다.
  - `delete_todo(todo_id)` : 선택한 할 일을 삭제합니다.
  - `show_incomplete_todos()` : 완료하지 않은 할 일만 출력합니다.

  - `save_todos()` : 할 일 목록을 JSON 파일에 저장합니다.
  - `load_todos()` : JSON 파일에서 할 일 목록을 불러옵니다.
  - 프로그램 실행 시 기존 할 일 목록을 불러옵니다.
  - 할 일이 추가, 수정, 삭제될 때 파일에 저장합니다.
"""
from datetime import datetime
import json
import os
from todo import Todo, ImportantTodo

class TodoManager:

  # 필요한 변수 : 할일 목록, 파일경로
  def __init__(self):
    self.todos = []
    self.file_path = os.path.dirname(__file__) + os.path.sep + "todos.json"
    # 프로그램 실행 시 기존 할 일 목록을 불러옵니다.
    self.load_todos()

  # 할일 추가
  def add_todo(self):
    # 할일 입력
    try:
      title = input("할 일 : ").strip()

      if not title:
        # raise : 예외 강제 발생
        raise ValueError("할 일 제목은 반드시 입력해주세요!")

      due_date = input("마감일 (YYYY-MM-DD) : ")

      # 2026-11-30 문자열 형식의 데이터를 날짜 데이터로 변환
      datetime.strptime(due_date, "%Y-%m-%d")

      important = input("중요한 할 일인가요? (y/n) : ").lower()

      # 할일 번호 자동 생성
      # - [1, 2, 3]
      todo_id = max( [ todo.id for todo in self.todos ], default=0 ) + 1

      if important == "y":
        priority = input("중요도 (높음/보통/낮음): ")

        if priority not in ["높음", "보통", "낮음"]:
          raise ValueError("잘못된 중요도입니다.")

        todo = ImportantTodo(todo_id, title, due_date, False, priority)

      else:
        todo = Todo(todo_id, title, due_date, False)

      # 할 일 목록에 추가
      self.todos.append(todo)

      # json 파일로 저장
      self.save_todos()

      print("할 일이 등록되었습니다!")
      
    except ValueError as e:
      print(f"입력 오류 : {e}")
      

  # 할 일 목록 출력
  def show_todos(self):
    if not self.todos:
      print("등록된 할 일이 없습니다.")
      return

    for todo in self.todos:
      print(todo)
      print()

  # 할 일 완료 처리
  def complete_todo(self, todo_id):
    try:
      todo_id = int(todo_id)

      for todo in self.todos:
        if todo.id == todo_id:
          todo.complete()
          self.save_todos()
          print("할 일이 완료 처리 되었습니다!")
          return

      raise ValueError("존재하지 않는 할 일 번호입니다.")
          
    except ValueError as e:
      print(f"오류 : {e}")
      
  # 할 일 삭제
  def delete_todo(self, todo_id):
    try:
      todo_id = int(todo_id)

      for todo in self.todos:
        if todo.id == todo_id:
          self.todos.remove(todo)
          self.save_todos()
          print("할 일이 삭제되었습니다!")
          return

      raise ValueError("존재하지 않는 할 일 번호입니다.")
          
    except ValueError as e:
      print(f"오류 : {e}")

  # 미완료된 할 일 목록 출력
  def show_incomplete_todos(self):
    incomplete = [ todo for todo in self.todos if not todo.completed ]

    if not incomplete:
      print("미완료 할 일이 없습니다.")
      return

    for todo in self.todos:
      print(todo)
      print()


  # 할일 목록 저장
  def save_todos(self):
    data = []

    for todo in self.todos:
      item = {
        "id" : todo.id,
        "title" : todo.title,
        "due_date" : todo.due_date,
        "completed" : todo.completed
      }

      # 우선순위가 있는 경우
      if isinstance(todo, ImportantTodo):
        item["priority"] = todo.priority

      data.append(item)

      # 파일로 저장
      with open(self.file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)

  # 할일 목록 불러오기
  def load_todos(self):
    try:
      # 파일 존재하지 않으면
      if not os.path.exists(self.file_path):
        self.todos = []
        return

      # 파일이 존재하면
      with open(self.file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

      # 데이터 읽어오기
      for item in data:
        # 중요도가 있는 할일
        if "priority" in item:
          todo = ImportantTodo(
            item["id"], item["title"], item["due_date"],
            item["completed"], item["priority"]
            )
        # 할일
        else:
          todo = Todo(
            item["id"], item["title"], item["due_date"], item["completed"]
          )
        
        # 할일 목록에 읽어온 할일 추가
        self.todos.append(todo)

    except FileNotFoundError:
      self.todos = []
      print("저장 파일이 존재하지 않습니다.")

    except json.JSONDecodeError:
      self.todos = []
      print("JSON 파일 형식이 올바르지 않습니다.")



