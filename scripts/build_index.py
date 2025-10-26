#!/usr/bin/env python3
"""
Build search index for plagiarism detection corpus
"""

import sys
import os
import argparse
import logging
from pathlib import Path

# Add project root to Python path (go up one level from scripts folder)
project_root = Path(__file__).parent.parent  # Changed from .parent.parent to .parent.parent
sys.path.insert(0, str(project_root))

def setup_logging(verbose=False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description='Build plagiarism detection index')
    parser.add_argument(
        '--corpus', 
        '-c', 
        default='data/corpus',
        help='Path to corpus directory (default: data/corpus)'
    )
    parser.add_argument(
        '--index', 
        '-i', 
        default='data/indexes',
        help='Path to index directory (default: data/indexes)'
    )
    parser.add_argument(
        '--verbose', 
        '-v', 
        action='store_true',
        help='Enable verbose logging'
    )
    return parser.parse_args()

def validate_paths(corpus_path, index_path):
    """Validate input and output paths"""
    corpus_path = Path(corpus_path)
    index_path = Path(index_path)
    
    if not corpus_path.exists():
        logging.error(f"Corpus directory not found: {corpus_path}")
        logging.info("Please create the directory and add documents")
        return False
    
    if not corpus_path.is_dir():
        logging.error(f"Corpus path is not a directory: {corpus_path}")
        return False
    
    # Count documents in corpus
    supported_extensions = {'.txt', '.pdf', '.docx'}
    documents = []
    for ext in supported_extensions:
        documents.extend(list(corpus_path.glob(f'*{ext}')))
        documents.extend(list(corpus_path.glob(f'**/*{ext}')))
    
    if not documents:
        logging.error(f"No supported documents found in {corpus_path}")
        logging.info("Supported formats: .txt, .pdf, .docx")
        return False
    
    logging.info(f"Found {len(documents)} documents in corpus")
    return True

def main():
    """Main function to build the search index"""
    args = parse_arguments()
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        from detector.core import PlagiarismDetector
    except ImportError as e:
        logger.error(f"Failed to import PlagiarismDetector: {e}")
        logger.info("Make sure:")
        logger.info("1. The detector package is installed")
        logger.info("2. You're running from the project root")
        logger.info("3. All dependencies are installed")
        return 1
    
    # Validate paths
    valid = validate_paths(args.corpus, args.index)
    if not valid:
        return 1
    
    corpus_path = Path(args.corpus)
    index_path = Path(args.index)
    
    try:
        # Initialize detector
        detector = PlagiarismDetector()
        
        # Create index directory
        index_path.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Building index from: {corpus_path}")
        logger.info(f"Saving index to: {index_path}")
        
        # Check if index_corpus method exists
        if not hasattr(detector, 'index_corpus'):
            logger.error("PlagiarismDetector has no 'index_corpus' method")
            logger.info("You need to implement this method in the core class")
            return 1
        
        # Build index
        success = detector.index_corpus(str(corpus_path), str(index_path))
        
        if success:
            logger.info("✅ Index built successfully!")
            
            # Show index statistics if available
            if hasattr(detector, 'get_index_stats'):
                stats = detector.get_index_stats(str(index_path))
                logger.info(f"Index statistics: {stats}")
                
            return 0
        else:
            logger.error("❌ Failed to build index")
            return 1
            
    except Exception as e:
        logger.error(f"Unexpected error during index building: {e}")
        if args.verbose:
            logger.exception("Detailed traceback:")
        return 1

if __name__ == '__main__':
    sys.exit(main())