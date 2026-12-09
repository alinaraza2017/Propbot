# Appendix D

## General Coding Standards & Guidelines

- Follow a consistent variable naming convention throughout the code. E.g.

- Snakecase (words are delimited by “_” like: variable_one)

- Pascalcase (words are delimited by capital letters like: VariableOne)

- Camelcase (words are delimited by capital letters except the initial word like: variableOne)

- Hungarian Notation (describes the variable type or purpose at the start of the variable name like: arrDistributeGroup)

- Use naming that visually describes scope like privateField, Const etc

- Use read only/immutable when a field’s value should not be changed after initialization

- Use only get, for properties that should not be updated from outside

- Name functions according to their functionalities.

- Insert appropriate comments to make the code understandable to any reader. Additionally follow a consistent style to do so. E.g.

/* the below function will be used for the addition of two variables*/

int Add(){

//logic of the function

}

Avoid commenting on obvious things

- Make use of indentation for indicating the start and end of the control structures along with a clear specification of where the code is between them.

- Follow consistent naming convention for files and folders. 

- Follow proper structure for classes

- Group code entities logically into projects/packages/modules/folders

- Separate logical layers of application into different modules/services/utilities etc.

- User separate files for each class, struct, interface, enum etc. Name of the file and the enclosing entity must be same. E.g., class Employee in Employee.cs/Employee.java

- Define and use everything within the minimum scope possible

- Use proper access modifier for all code entities if required

- Code entities should have maximum cohesion and least coupling possible.

- Follow DRY law.

- Do not repeat code.

- A piece of knowledge should exist only in one place within the codebase/application

- Reuse code as much as possible

- Always write short methods

- Single method should not have too many logic, long conditional flow or too many parameters

- Strictly follow Single Responsibility Principle (SRP) when writing methods, classes, modules, projects, packages, or any other code entities.

- Write classes and other code entities that are easy to extend without modification.

- Handle exceptions

- Log exception and other significant event details

- Follow a consistent convention for logging all over the application

