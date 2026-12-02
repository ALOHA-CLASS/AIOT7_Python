from manager import TodoManager

def main():
  manager = TodoManager()

  while True:
    print()
    print("========== TODO LIST ==========")
    print("1. 할 일 등록")
    print("2. 전체 할 일 조회")
    print("3. 할 일 완료")
    print("4. 할 일 삭제")
    print("5. 미완료 할 일 조회")
    print("6. 프로그램 종료")
    print("==============================")

    try:
      menu = int(input("메뉴 선택 : "))

      if menu == 1:
        manager.add_todo()
      elif menu == 2:
        manager.show_todos()
      elif menu == 3:
        todo_id = input("할 일 번호 : ")
        manager.complete_todo(todo_id)
      elif menu == 4:
        todo_id = input("할 일 번호 : ")
        manager.delete_todo(todo_id)
      elif menu == 5:
        manager.show_incomplete_todos()
      elif menu == 6:
        print("프로그램을 종료합니다!")
        break
      else:
        print("올바른 메뉴 번호를 입력하세요.")

    except ValueError:
      print("메뉴 번호는 숫자로 입력해주세요!")

# __name__ : 현재 파이썬 파일(모듈) 이름
# __name__ 을 모듈로 import(불러와서) 실행한 경우 : main
# __name__ 을 직접 실행한 경우 : __main__ 
if __name__ == "__main__":
  main()