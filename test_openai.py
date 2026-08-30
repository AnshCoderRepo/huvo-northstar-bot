import openai, sys
print('OpenAI version:', getattr(openai, '__version__', 'unknown'))
print('sys.path first entries:', sys.path[:5])
