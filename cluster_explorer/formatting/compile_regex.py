#!/usr/bin/env python3

import re 

def compile_regex(pattern_list):
    updated_pattern_list = []
    for gpu_format in pattern_list:
        gpu_format = gpu_format.replace('?', '__Q__').replace('*', '__STAR__')
        gpu_format = re.escape(gpu_format)
        gpu_format = gpu_format.replace('__Q__', r':?(\d+)?')  
        gpu_format = gpu_format.replace('__STAR__', r'.*') 
        regex_pattern = '^' + gpu_format + '$'
        regex = re.compile(regex_pattern)
        updated_pattern_list.append(regex)
    return updated_pattern_list