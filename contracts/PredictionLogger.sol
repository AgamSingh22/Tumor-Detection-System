// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * @title PredictionLogger
 * @dev A smart contract to log brain tumor detection predictions immutably.
 */
contract PredictionLogger {
    // A structure to hold the details of each prediction
    struct Prediction {
        string userId;
        string fileHash;
        string predictionLabel;
        uint256 timestamp;
        bytes32 transactionHash;
    }

    // An array to store all prediction records
    Prediction[] public predictions;

    // An event that is emitted each time a prediction is logged
    event PredictionLogged(
        uint256 indexed recordId,
        string userId,
        string fileHash,
        string predictionLabel,
        uint256 timestamp,
        bytes32 transactionHash
    );

    /**
     * @dev Logs a new prediction record to the blockchain.
     * @param _userId A unique identifier for the user.
     * @param _fileHash The SHA-256 hash of the input image file.
     * @param _predictionLabel The model's prediction result.
     * @param _transactionHash The hash of the transaction itself.
     */
    function logPrediction(
        string memory _userId,
        string memory _fileHash,
        string memory _predictionLabel,
        bytes32 _transactionHash
    ) public {
        uint256 recordId = predictions.length;

        // Create and store the new prediction record
        predictions.push(Prediction({
            userId: _userId,
            fileHash: _fileHash,
            predictionLabel: _predictionLabel,
            timestamp: block.timestamp,
            transactionHash: _transactionHash
        }));

        // Emit an event to notify listeners of the new record
        emit PredictionLogged(
            recordId,
            _userId,
            _fileHash,
            _predictionLabel,
            block.timestamp,
            _transactionHash
        );
    }

    /**
     * @dev Returns the total number of predictions logged.
     * @return The count of all prediction records.
     */
    function getPredictionCount() public view returns (uint256) {
        return predictions.length;
    }
}