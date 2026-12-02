class Todo:

  # 생성자를 정의하고, 인스턴부를 선언합니다.
  def __init__(self, id, title, due_date, completed=False):
    self.id = id
    self.title = title
    self.due_date = due_date
    self.completed = completed

  # 할일 완료 처리
  def complete(self):
    self.completed = True
    print("{}. {}".format(self.id, self.title))
    print("할 일이 완료되었습니다!")

  def __str__(self):
    return "{}. {} / {} / {}".format(self.id, self.title, self.completed, self.due_date)



# Todo 클래스를 상속받아 ImportantTodo 클래스 정의
class ImportantTodo(Todo):

  # 중요도 
  def __init__(self, id, title, due_date, completed=False, priority=0):
    super().__init__(id, title, due_date, completed)
    self.priority = priority

  def __str__(self):
    return super().__str__() + "({})".format(self.priority)
